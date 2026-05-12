import json
import logging
import os


logger = logging.getLogger(__name__)


class ProblemStore:
    @staticmethod
    def get_solved_problem_set():
        try:
            with open("solved_problems.json", "r", encoding="utf-8") as file_handle:
                return set(json.load(file_handle))
        except FileNotFoundError:
            return set()

    @staticmethod
    def set_solved_problem(problem_name):
        solved_set = ProblemStore.get_solved_problem_set()
        solved_set.add(problem_name)
        with open("solved_problems.json", "w", encoding="utf-8") as file_handle:
            json.dump(sorted(solved_set), file_handle, ensure_ascii=False, indent=2)

    @staticmethod
    def get_problem_details(problem_name):
        with open(f"problems/{problem_name}.json", "r", encoding="utf-8") as file_handle:
            return json.load(file_handle)

    @staticmethod
    def get_all_problem_names():
        try:
            file_list = os.listdir("./problems")
            problem_names = sorted(file_name.rsplit(".", 1)[0] for file_name in file_list if file_name.endswith(".json"))
            logger.info("Total problems found: %s", len(problem_names))
            return problem_names
        except FileNotFoundError:
            logger.error("Problems directory not found.")
            return []