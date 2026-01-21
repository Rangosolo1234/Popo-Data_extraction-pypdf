import pdfplumber
import pandas as pd
import re

def extract_census_data(pdf_path, start_page, end_page, output_csv):
    all_data = []

    print(f"Processing {pdf_path} from page {start_page} to {end_page}...")

    with pdfplumber.open(pdf_path) as pdf:
        for i in range(start_page - 1, end_page):
            try:
                page = pdf.pages[i]
                text = page.extract_text()
                
                lines = text.split('\n')
                region_name = "Unknown"
                
                for j, line in enumerate(lines):
                    # logic: find a line that is uppercase, short, and not part of the table header
                    clean_line = line.strip()
                    if clean_line.isupper() and "TABLE" not in clean_line and "AGE" not in clean_line:
                        region_name = clean_line
                        break
                
                print(f"Page {i+1}: Detected Region -> {region_name}")

                tables = page.extract_tables(table_settings={
                    "vertical_strategy": "text", 
                    "horizontal_strategy": "text",
                    "snap_tolerance": 3
                })

                for table in tables:
                    df = pd.DataFrame(table)

                    
                    if df.shape[1] >= 8:
                        left_block = df.iloc[:, 0:4].copy()
                        left_block.columns = ["Age", "Male", "Female", "Total"]
                        
                        # Select Right Block
                        right_block = df.iloc[:, 4:8].copy()
                        right_block.columns = ["Age", "Male", "Female", "Total"]

                        # Stack them
                        combined = pd.concat([left_block, right_block], ignore_index=True)
                        
                        # Add the Region Column
                        combined.insert(0, "Region", region_name)

                        # --- 4. Cleaning ---
                        # Remove rows that are headers (contain "Age" or "Male")
                        combined = combined[~combined["Age"].astype(str).str.contains("Age|Total", case=False, na=False)]
                        # Remove rows where age is null
                        combined = combined[combined["Age"].notna()]
                        
                        # remove comas from numbers
                        cols_to_clean = ["Male", "Female", "Total"]
                        for col in cols_to_clean:
                            combined[col] = combined[col].astype(str).str.replace(",", "").str.replace("\n", "").str.strip()

                        all_data.append(combined)
            except Exception as e:
                print(f"Error processing page {i+1}: {e}")

    # Save to csv
    if all_data:
        final_df = pd.concat(all_data, ignore_index=True)
        final_df.to_csv(output_csv, index=False)
        print(f"Success! Extracted {len(final_df)} rows. Saved to '{output_csv}'.")
        return final_df
    else:
        print("No data extracted. Please check the page range or PDF layout.")
        return None


pdf_filename = "2019-Kenya-population-and-Housing-Census-Volume-3-Distribution-of-Population-by-Age-and-Sex.pdf" 

# Page Range
start_page_num = 469
end_page_num = 515

extract_census_data(pdf_filename, start_page_num, end_page_num, "census_data.csv")