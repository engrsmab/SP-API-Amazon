
from amazon import Amazon
import pandas as pd

class ProductHunting:
    def __init__(self) -> None:
        
        self.ams = Amazon()
        self.ams.get_self_authorize_access_token()
        self.ams.signing_in()

        self.file_path = "product_files/Entertainment-Trading.csv"
    def read_file(self):
        try:
            if self.file_path.split(".")[1] == "xlsx":
                self.file = pd.read_excel(self.file_path)
            else:
                self.file = pd.read_csv(self.file_path)
        except FileNotFoundError as e:
            return [False,f"File Not Found: {str(e)}"]
        
        return [True]
    def check_restriction_by_asin(self):
        try:
            asin_list = self.file['ASIN'].to_list()
        except:
            print("No ASIN Column found in the file.")
            return False
        # x = 3
        for asin in asin_list:
            status,condition = self.ams.check_product_by_asin(asin)
            if status:
                not_generic = self.ams.get_product_detail_via_asin(asin)
                v = f"Ungated, Brand: {not_generic[1]}"
                if not_generic[0]:
                    data = pd.DataFrame(
                        {"ASIN":[asin],"Conditions":[condition]}
                    )
                    v += " ADDED"
                    # if x == 0:
                    #     data.to_csv(f"filtered_{self.file_path.split('.')[0]}.csv",mode='w', index=False, header=True)
                    # else:
                    data.to_csv(f"filtered_{self.file_path.split('.')[0]}.csv",mode='a', index=False, header=False) 
                
            else:
                v = "Gated"
            print(asin,v)
            self.file = self.file[self.file['ASIN'] != asin]
            self.file.to_csv(self.file_path.split('.')[0]+".csv",mode='w',index=False,header=True)
            # x += 1
    def competator_analysis_bot(self):
        try:
            asin_list = self.file['ASIN'].to_list()
        except:
            print("No ASIN Column found in the file.")
            return False
        i = 0
        for asin in asin_list:
            status,other_sellers,price = self.ams.get_other_offers(asin)
            if status:
                if other_sellers == None:
                    print("Other Sellers is None")
                    
                if price == None:
                    print("Price is None")


                if (other_sellers == None or price == None) or (other_sellers <=10 and price >= 15.0):
                    print(asin,"ADDED")
                    df = pd.DataFrame({"ASIN":[asin],"Conditions":[self.file['Conditions'][i]],"Other Sellers":[str(other_sellers)],"Listing Price":[price]})
                    if i == 0:
                        df.to_csv(f"comp_{self.file_path.split('.')[0]}.csv",mode='w', index=False, header=True)
                    else:
                        df.to_csv(f"comp_{self.file_path.split('.')[0]}.csv",mode='a', index=False, header=False) 
                else:
                    print(asin,"Rejected")
            else:
                print(asin,other_sellers)
            i += 1
    def palletfly_report(self):
        original_file = pd.read_excel("PalletFlyListings.xlsx")
        i = 0
        for asin in self.file['ASIN'].to_list():
            
            status,other_sellers,buy_box = self.ams.get_other_offers(asin)
            if status:
                print(asin)
                moq = original_file.loc[original_file['ASIN'] == asin, 'MOQ'].values[0]
                price = original_file.loc[original_file['ASIN'] == asin, 'Price'].values[0]
                df = pd.DataFrame({"ASIN":[asin],"Other Sellers":[str(other_sellers)],"Listing Price":[buy_box],"MOQ":[str(moq)],"Price":[str(price)],"Investment":[str(float(moq)*float(price))]})
                
                if i == 0:
                    df.to_csv(f"comp_{self.file_path.split('.')[0]}.csv",mode='w', index=False, header=True)
                else:
                    df.to_csv(f"comp_{self.file_path.split('.')[0]}.csv",mode='a', index=False, header=False) 
            else:
                print(asin,other_sellers)
            i += 1
    def search_by_keyword(self):
        try:
            subject = self.file['ItemName'].to_list()
        except:
            print("No Item Name Column found")
            return False
        item_no = 0
        for item in subject:
            if float(self.file["USD"][item_no]) <= 50.0:
                status,asins = self.ams.get_product_detail_via_keyword(item)
                if status:
                    print(f"{str(len(asins))} ASINs Found for keyword: {item}")
                
                    for asin in asins:
                        status,conditions = self.ams.check_product_by_asin(asin)
                        if status:
                            pdf = pd.DataFrame({"ASIN":[asin],"Conditions":[conditions],"ItemName":[item]})
                            # if i == 0:
                            #     pdf.to_csv(f"{self.file_path.split('.')[0]}_asins.csv",mode='w', index=False, header=True)
                            #     i += 1
                            # else:
                            pdf.to_csv(f"{self.file_path.split('.')[0]}_asins.csv",mode='a', index=False, header=False) 
                            print(asin,"ADDED")
                        else:
                            print(asin,conditions)
                    
                    self.file = self.file[self.file['ItemName'] != item]
                    self.file.to_csv("product_files/Entertainment-Trading.csv",mode='w',index=False,header=True)
                else:
                    print(asins)
            else:
                print("Item: ",item,"greater than 50.0 USD")
            item_no += 1
           
            

            
        
tool = ProductHunting()
tool.read_file()
# tool.check_restriction_by_asin()
tool.search_by_keyword()