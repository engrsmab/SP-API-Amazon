import requests,datetime,mws
import boto3,json,random,time
from requests_auth_aws_sigv4 import AWSSigV4
from requests_aws4auth import AWS4Auth
from code_req import selenium_path,driver_configurations

from selenium import webdriver
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.common.by import By
from selenium.webdriver.support.wait import WebDriverWait
from selenium.webdriver.common.action_chains import ActionChains
from selenium.webdriver.common.keys import Keys

class Amazon:
   
    def __init__(self) -> None:
        self.refresh_token = "<Secret>"
       
        self.client_id = "<Client-ID>"
        self.client_secret = "<Secret>"
        self.aws_account_id = "637423247619"
        self.USA = "ATVPDKIKX0DER"
        self.region = "us-east-1" #north america
        self.service = 'execute-api'
        self.access_key = "<Secret>"
        self.secret_key = "<Secret>"
        self.seller_id = "<Secret>"  # Merchant Token (under business information of account info in settings)
        
    def signing_in(self):
        session = boto3.Session(
            aws_access_key_id=self.access_key,
            aws_secret_access_key=self.secret_key,
            region_name=self.region  
        )
        credentials = session.get_credentials().get_frozen_credentials()
        self.aws_auth = AWS4Auth(credentials.access_key, credentials.secret_key, session.region_name, 'execute-api')

    def get_restricted_access_token(self):
        rdt_url = 'https://sellingpartnerapi-na.amazon.com/tokens/2021-03-01/restrictedDataToken'
        payload = {
            "restrictedResources": [
                {
                    "method": "GET",
                    "path": "/listings/2021-08-01/restrictions",
                    "dataElements": ["restrictions"]
                }
            ]
        }
        response = requests.post(rdt_url, json=payload, headers=self.headers)

        # Check response
        if response.status_code == 200:
            rdt = response.json()['restrictedDataToken']
            print("Restricted Data Token (RDT):", rdt)
        else:
            print("Error:", response.json())

    
    def get_self_authorize_access_token(self):
        token_url = 'https://api.amazon.com/auth/o2/token'

        # Request payload
        payload = {
            'grant_type': 'refresh_token',
            'refresh_token': self.refresh_token,
            'client_id': self.client_id,
            'client_secret': self.client_secret
        }
        response = requests.post(token_url, data=payload)
        if response.status_code == 200:
            self.access_token = response.json()['access_token']
            print("Access Token Found")
            self.set_headers()
        else:
            print("Error:", response.json())

    def get_access_token(self):
        url = "https://api.amazon.com/auth/o2/token"
        data = {
            "grant_type": "client_credentials",
            "client_id": self.client_id,
            "client_secret": self.client_secret,
            "scope": "sellingpartnerapi::migration"
        }
        response = requests.post(url, data=data)
        self.access_token = response.json().get('access_token')
        # print("access token: ",self.access_token)
        self.set_headers()
    def set_headers(self):
        self.headers = {
            'x-amz-access-token': self.access_token,
            'x-amz-date': self.get_current_time(),
            'Content-Type': 'application/json',
        }
        
      
    def get_current_time(self,special=False,now=False):
        current_time = datetime.datetime.now()
        if not special and not now:
            return current_time.strftime('%Y-%m-%dT%H:%M:%SZ')
        elif special and not now:
            return current_time.strftime('%y%m%dT%H%M%SZ')
        else:
            return current_time.strftime("%Y-%m-%d")
    
    def check_product_by_asin(self,asin):
        conditionTypes = ["collectible_like_new","collectible_very_good","collectible_acceptable","collectible_good","refurbished_refurbished","new_new","used_acceptable","used_like_new","used_very_good","used_good"]
        self.headers['x-amz-date'] = self.get_current_time(special=True)
        url = f'https://sellingpartnerapi-na.amazon.com/listings/2021-08-01/restrictions?asin={asin}&sellerId={self.seller_id}&marketplaceIds={self.USA}'

        response = requests.get(url, headers=self.headers,auth=self.aws_auth)
        if response.status_code == 200:
            restrictions = response.json()
            # print(restrictions)
            # print(self.headers['x-amz-date'])


        
            for product in restrictions['restrictions']:
                if product['reasons'][0]['reasonCode'] != "ASIN_NOT_FOUND":
                    conditionTypes.remove(product['conditionType'])
                else:
                    return [False,"This ASIN is not found"]
             
           
                
            if len(conditionTypes) > 0:
                return [True,",".join(conditionTypes)]
            else:
                return [False,"This ASIN is not Sellable in any condition"]

        else:
            return [False,f"Unable to make this request. Status code: {str(response.status_code)}"]
    def get_orders(self):
        url = f"https://sellingpartnerapi-na.amazon.com/orders/v0/orders/marketplaceIds={self.USA}"
        response = requests.get(url, headers=self.headers,auth=self.aws_auth)
        restrictions = response.json()
        print(restrictions)
    def get_product_detail_via_asin(self,asin):
        old_version = "2020-12-01"
        new_version = "2022-04-01"
        url = f"https://sellingpartnerapi-na.amazon.com/catalog/{new_version}/items/{asin}?marketplaceIds={self.USA}&includedData=salesRanks,summaries"
        response = requests.get(url, headers=self.headers,auth=self.aws_auth)
        if response.status_code == 200:
            details = response.json()
            # print(details)
            try:
                if details['summaries'][0]['brand'].lower() != "generic":
                    return [True,details['summaries'][0]['brand']]
            except:
                return [True,"Unknown"]
            return [False,"Generic"]
        else:
            # print("Error: ",response.status_code)
            # print(response.json())
            return [False,f"Error: {str(response.status_code)}"]
    def get_product_detail_via_keyword(self,keyword):
        url = f"https://sellingpartnerapi-na.amazon.com/catalog/2022-04-01/items?keywords={keyword}&marketplaceIds={self.USA}"
        response = requests.get(url, headers=self.headers,auth=self.aws_auth)
        if response.status_code == 200:
            details = response.json()
            # print("Keys: ",details.keys())
            # print("No of Brands: ",len(details['refinements']['brands']))
           
            asins = []
            for asin in details['items']:
             
                try:
                    if asin['summaries'][0]['brand'].lower() != "generic" and asin['summaries'][0]['brand'].lower() != "independently published":
                        asins.append(asin['asin'])
                except:
                    asins.append(asin['asin'])
           
            return [True,asins]
        else:
            print("Error: ",response.status_code)
            print(response.json())
            return [False,f"Error: {str(response.status_code)}"]
    def product_page_checker(self,asin):
        self.self.driver.get(f"https://www.amazon.com/dp/{asin}")
    def get_other_offers(self,asin):
        url = f"https://sellingpartnerapi-na.amazon.com/products/pricing/v0/competitivePrice?Asins={asin}&MarketplaceId={self.USA}&ItemType=Asin"
        response = requests.get(url, headers=self.headers,auth=self.aws_auth)
        if response.status_code == 200:
            details = response.json()
          
            try:
                price = float(details['payload'][0]['Product']['CompetitivePricing']['CompetitivePrices'][0]['Price']['LandedPrice']['Amount'])
            except:
                price = None
            try:
                other_sellers = details['payload'][0]['Product']['CompetitivePricing']['NumberOfOfferListings'][0]['Count']
            except:
                other_sellers = None
            return [True,other_sellers,price]
           
        else:
            print("Error: ",response.status_code)
            print(response.json())
            return [False,f"Error: {str(response.status_code)}",""]
    def initiate_selenium(self):
        options = driver_configurations()
        self.driver = webdriver.Chrome(selenium_path, options=options)
        options.add_argument("user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36")
        self.cookies = [
            {"name": "session-id", "value": "137-1678386-1672723", "domain": ".amazon.com"},
            {"name": "session-token", "value": "JdKmAcLG4emw1sU21KPXo9qSo2JdrQiN5iB+jb3uhbC2fBbDX3K+jRXETAbV6bn88drqY2oLTxn7atzKBUMrrAVuVYcg5gQNC9G5eWfmnce4GlGbJv0at2pNen+E1cY8e0fSZwrah5NlZUX5yMVFiS3xRBIqfk7EnVGlkp76FlC7WPl8hyQ148ZhmjNy+H08Jju01IoWxmTshxcJiip+5l/0Clfz+MDdO0A/AI0zD8ZWVxwOoNdmafuURQNTJQ1rFiQsMZh+p0XuQlYeFqBK6HlWS/lqjJhI7DIE2xHzLmj56x6ebB90ZYge/E8gwFX0Z5m6UPzZHfXAGaULQ/+13fYGttVyD58siMHY++MiNPF3Mrd/nb1xUGMk0IIzfp/u", "domain": ".amazon.com"},
            # {"name": "session-id-time", "value": "2082787201l", "domain": ".amazon.com"},
        ]
        self.driver.get("https://www.amazon.com/dp/B07QK7XXLV")
        # time.sleep(3)
        for cookie in self.cookies:
            self.driver.add_cookie(cookie)
        self.driver.refresh()
        WebDriverWait(self.driver, 10).until(EC.visibility_of_element_located((By.XPATH, "//span[@id='nav-global-location-data-modal-action']")))
        self.driver.find_element(By.XPATH,"//span[@id='nav-global-location-data-modal-action']").click()

        zip_entry_box = "//input[@id='GLUXZipUpdateInput']"
        WebDriverWait(self.driver, 10).until(EC.visibility_of_element_located((By.XPATH, zip_entry_box)))
        zip_entry = self.driver.find_element(By.XPATH,zip_entry_box)
        zip_entry.clear()
        for i in "33702":
            time.sleep(random.uniform(0.02, 0.1))
            zip_entry.send_keys(i)
        # Allow some time for the page to load
        self.driver.find_element(By.XPATH,"//input[@aria-labelledby='GLUXZipUpdate-announce']").click()
        time.sleep(3)
        self.driver.refresh()

    def get_data_via_selenium(self,asin):
        self.driver.get(f"https://www.amazon.com/dp/{asin}")
        try:
            monthly_sales_element = self.driver.find_element(By.XPATH, "//span[@id='social-proofing-faceout-title-tk_bought']")
            monthly_sales = monthly_sales_element.text
        except Exception as e:
            monthly_sales = "Not available"


        try:
            price_element = self.driver.find_element(By.XPATH, "//div[@id='apex_desktop_newAccordionRow']//span[@class='a-price aok-align-center reinventPricePriceToPayMargin priceToPay']")
            listed_price = price_element.text
        except Exception as e:
            listed_price = "Not available"


        try:
            ratings_element = self.driver.find_element(By.XPATH, "//span[@id='acrPopover']")
            ratings = ratings_element.get_attribute("title")
        except Exception as e:
            ratings = "Not available"

        
        try:
            reviews_element = self.driver.find_element(By.XPATH, "//span[@id='acrCustomerReviewText']")
            reviews = reviews_element.text
        except Exception as e:
            reviews = "Not available"

        print(f"Monthly Sales: {monthly_sales}")
        print(f"Listed Price: {listed_price}")
        print(f"Ratings: {ratings}")
        print(f"Reviews: {reviews}")
        return [monthly_sales,listed_price,ratings,reviews]

        # for idx, comment in enumerate(review_comments, 1):
        #     print(f"{idx}. {comment}")

        # Close the browser
        # self.driver.quit()

# ams = Amazon()
# ams.initiate_selenium()
# ams.get_data_via_selenium("B001B5JT8C")
# ams.get_self_authorize_access_token()
# ams.signing_in()
# print(ams.check_product_by_asin("B0CPJ8715P"))
# ams.get_product_detail_via_asin("B0C3H9MJQV")
# ams.get_product_detail_via_keyword("Pet Foods")
# ams.get_other_offers("B001B5JT8C")
# ams.product_page_checker("B0C3H9MJQV")



