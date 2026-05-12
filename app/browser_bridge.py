from selenium import webdriver
from selenium.webdriver.chrome.options import Options


DEFAULT_DEBUGGER_ADDRESS = "127.0.0.1:9222"


def create_attached_driver(debugger_address=DEFAULT_DEBUGGER_ADDRESS):
    chrome_options = Options()
    chrome_options.add_experimental_option("debuggerAddress", debugger_address)
    return webdriver.Chrome(options=chrome_options)