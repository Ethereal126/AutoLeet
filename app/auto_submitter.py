import logging

import clipboard
from selenium.common.exceptions import TimeoutException, WebDriverException
from selenium.webdriver import ActionChains
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait

from app.browser_bridge import create_attached_driver
from app.problem_store import ProblemStore
from utils.utils import get_element_by_xpath, sleep


logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

MAX_RETRIES_PER_PROBLEM = 4

IS_SOLUTION_ACCEPTED_DIV_XPATH = "/html/body/div[1]/div[2]/div/div/div[4]/div/div/div[11]/div/div/div/div[2]/div/div[1]/div[1]/div[1]/span"
QUESTIONS_SUBMIT_ACCEPTED_XPATH = "/html/body/div[1]/div[2]/div/div/div[4]/div/div/div[4]/div/div[1]/div[1]/div[2]"


def _wait_any_visible(driver, locators, timeout=10):
    last_error = None
    for by, value in locators:
        try:
            return WebDriverWait(driver, timeout).until(
                EC.visibility_of_element_located((by, value))
            )
        except Exception as exc:
            last_error = exc
    if last_error:
        raise last_error


def _wait_any_clickable(driver, locators, timeout=10):
    last_error = None
    for by, value in locators:
        try:
            return WebDriverWait(driver, timeout).until(
                EC.element_to_be_clickable((by, value))
            )
        except Exception as exc:
            last_error = exc
    if last_error:
        raise last_error


class AutoSubmitter:
    def __init__(self):
        self.driver = create_attached_driver()

    def _reattach_driver(self):
        try:
            self.driver.quit()
        except Exception:
            pass
        sleep(1)
        self.driver = create_attached_driver()

    def _get_editor_container(self):
        return _wait_any_visible(
            self.driver,
            [
                (By.CSS_SELECTOR, "div.monaco-editor"),
                (By.CSS_SELECTOR, "div.view-lines"),
                (By.XPATH, "//div[contains(@class,'monaco-editor')]"),
            ],
        )

    def _get_editor_input(self):
        return _wait_any_visible(
            self.driver,
            [
                (By.CSS_SELECTOR, "div.monaco-editor textarea.inputarea"),
                (By.CSS_SELECTOR, "textarea.inputarea"),
                (By.CSS_SELECTOR, "textarea[aria-label*='Editor']"),
                (By.CSS_SELECTOR, "textarea"),
            ],
        )

    def _get_submit_button(self):
        return _wait_any_clickable(
            self.driver,
            [
                (By.XPATH, "//button[normalize-space()='Submit']"),
                (By.XPATH, "//button[contains(., 'Submit') and not(@disabled)]"),
                (By.CSS_SELECTOR, "button[data-e2e-locator='console-submit-button']"),
            ],
        )

    def _classify_failure(self, exc):
        message = str(exc).lower()

        if isinstance(exc, FileNotFoundError):
            return "missing problem json"
        if "target frame detached" in message:
            return "frame detached"
        if isinstance(exc, TimeoutException):
            return "element wait timeout"
        if "no such element" in message:
            return "page element not found"
        if "stale element reference" in message:
            return "stale element reference"
        if isinstance(exc, KeyError):
            return "invalid problem json schema"
        if isinstance(exc, WebDriverException):
            return "webdriver exception"
        return "unknown failure"

    def _is_frame_detached(self, exc):
        return "target frame detached" in str(exc).lower()

    def _fill_code(self, code):
        editor_container = self._get_editor_container()
        self.driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", editor_container)
        ActionChains(self.driver).move_to_element(editor_container).click().perform()

        editor_input = self._get_editor_input()
        editor_input.click()
        editor_input.send_keys(Keys.CONTROL, "a")
        editor_input.send_keys(Keys.BACK_SPACE)
        clipboard.copy(code)
        editor_input.send_keys(Keys.CONTROL, "v")

    def _solve_once(self, problem_name):
        self.driver.get(f"https://leetcode.com/problems/{problem_name}")

        try:
            accepted_div = get_element_by_xpath(self.driver, QUESTIONS_SUBMIT_ACCEPTED_XPATH)
            if "Solved" in accepted_div.text:
                logger.info("[ALREADY_SOLVED]: %s", problem_name)
                ProblemStore.set_solved_problem(problem_name)
                return True
        except Exception:
            pass

        problem_details = ProblemStore.get_problem_details(problem_name)
        self._fill_code(problem_details["code"])

        submit_btn = self._get_submit_button()
        try:
            submit_btn.click()
        except WebDriverException:
            self.driver.execute_script("arguments[0].click();", submit_btn)

        is_solution_accepted = get_element_by_xpath(self.driver, IS_SOLUTION_ACCEPTED_DIV_XPATH)
        if is_solution_accepted.text == "Accepted":
            logger.info("[ACCEPTED]: %s", problem_name)
            ProblemStore.set_solved_problem(problem_name)
            sleep(1)
            return True

        raise Exception(f"{problem_name} {is_solution_accepted.text}")

    def solve_problem(self, problem_name):
        for attempt in range(1, MAX_RETRIES_PER_PROBLEM + 1):
            try:
                logger.info("[SOLVING]: %s (attempt %s/%s)", problem_name, attempt, MAX_RETRIES_PER_PROBLEM)
                if self._solve_once(problem_name):
                    return
            except Exception as exc:
                reason = self._classify_failure(exc)
                if self._is_frame_detached(exc) and attempt < MAX_RETRIES_PER_PROBLEM:
                    logger.warning(
                        "[RECOVER]: %s reason=frame detached action=reattach_driver attempt=%s/%s",
                        problem_name,
                        attempt,
                        MAX_RETRIES_PER_PROBLEM,
                    )
                    self._reattach_driver()
                    sleep(2)
                    continue

                logger.error("[FAILED]: %s reason=%s details=%s", problem_name, reason, exc)
                return

    def solve_all(self):
        logger.info("<<<< Starting Auto Submitter >>>>")
        for problem_name in ProblemStore.get_all_problem_names():
            if problem_name in ProblemStore.get_solved_problem_set():
                logger.info("[SKIP_ALREADY_DONE]: %s", problem_name)
                continue
            self.solve_problem(problem_name)
        logger.info("<<<< Exiting Auto Submitter >>>>")