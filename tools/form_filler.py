import os, time, random, json
from curl_cffi import requests
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.chrome.service import Service
from webdriver_manager.chrome import ChromeDriverManager
from . import config


class FormAutomation:
    def __init__(self):

        # init the service once to reuse across multiple runs if needed
        path = ChromeDriverManager().install()
        self.service = Service(path)

    def run(self, auth_data, request_number, text_data, file_paths):

        opts = Options()
        opts.add_experimental_option("detach", True)
        opts.add_argument("--disable-blink-features=AutomationControlled")
        opts.add_experimental_option("excludeSwitches", ["enable-automation"])
        
        driver = webdriver.Chrome(service=self.service, options=opts)
        
        try:
            # 1- cdp injection commands
            self._inject_browser_state(driver, auth_data)
            
            # 2- trigger workflow api
            self._trigger_workflow(auth_data['sid'], request_number)

            # 3- go to the form
            form_url = f"{config.BASE_URL}/Workflows/Form?workflow=mobile&lang=en-US&sessionid={auth_data['sid']}&tenant={config.TENANT}&nodeid=form"
            driver.get(form_url)

            # 4- wait for load
            if self._wait_for_load(driver):
                driver.execute_script("document.documentElement.style.display = 'block';")
                self._inject_text(driver, text_data)
                self._upload_files(driver, file_paths)
                print(f"🚀 Automation completed for Request: {request_number}")

        # in case anything happend 
        except Exception as e:
            print(f"🚨 Error during automation: {e}")
















    #============= HELPERS ====================================================================================================
    

    def _inject_browser_state(self, driver, auth_data):
        auth_logic = f"""
            localStorage.setItem('apps_storage', '{auth_data['full_json']}');
            localStorage.setItem('tenant', '{config.TENANT}');
            localStorage.setItem('sessionId', '{auth_data['sid']}');
            document.documentElement.style.display = 'none';
        """
        driver.execute_cdp_cmd("Page.addScriptToEvaluateOnNewDocument", {"source": auth_logic})
        driver.execute_cdp_cmd("Network.setBlockedURLs", {"urls": ["*.png", "*.jpg", "*.jpeg", "*.gif", "*.svg", "*.woff*"]})
        driver.execute_cdp_cmd("Network.enable", {})




    def _trigger_workflow(self, sid, request_number):
        trigger_url = f"{config.BASE_URL}/Workflows/Trigger/Fire?workflow=mobile&lang=en-US&sessionid={sid}&tenant={config.TENANT}&nodeid=list&requestnumber={request_number}"
        requests.post(trigger_url, json={"triggerNames": ["SessionTrigger1"]}, headers={"tenant": config.TENANT}, impersonate="chrome110")



    def _wait_for_load(self, driver, timeout=30):
        start = time.time()
        while time.time() - start < timeout:
            if driver.execute_script("return document.querySelector('#fullname') !== null;"):
                return True
            time.sleep(0.5)
        return False



    def _inject_text(self, driver, text_data):
        for key, val in text_data.items():
            time.sleep(random.uniform(0.1, 0.3))
            driver.execute_script("""
                let el = document.querySelector('#' + arguments[0]) || document.querySelector("[name='" + arguments[0] + "']");
                if(el) {
                    el.value = arguments[1];
                    ['input', 'change', 'blur'].forEach(e => el.dispatchEvent(new Event(e, {bubbles:true})));
                }
            """, key, val)


    def _upload_files(self, driver, file_paths):
        for field, path in file_paths.items():
            if path and os.path.exists(path):
                try:
                    xpath = f"//input[@type='file' and (@name='{field}' or contains(@data-bind, '{field}'))]"
                    file_input = driver.find_element("xpath", xpath)
                    file_input.send_keys(os.path.abspath(path))
                    time.sleep(0.3)
                    print(f"✅ Attached: {field}")
                except Exception as e:
                    print(f"❌ Failed {field}: {e}")

