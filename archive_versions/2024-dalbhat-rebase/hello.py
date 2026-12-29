import pandas as pd

gotra_file = "./NEPAL/gotra/गोत्र.xlsx"

# Read the Excel file into a pandas DataFrame, skipping the first three rows
df = pd.read_excel(gotra_file, header=3)

# Remove rows with all NaN values (empty lines)
df.dropna(how="all", inplace=True)

# Forward fill the NaN values in the first column to fill the subgroup names
df.iloc[:, 0].fillna(method="ffill", inplace=True)

# Rename the columns if needed
df.columns = ["", "Thar", "Gotra", "Prabar"]

# Convert each column to a list
data = {col: df[col].tolist() for col in df.columns}

# Display the data as lists
All_thars = data["Thar"]
All_Gotra =[]
# for gotra in df["Gotra"]:
#     if pd.notnull(gotra):  # Check if Gotra is not NaN
#         All_Gotra.append(gotra)
# # print(All_Gotra)
# for gotra in All_Gotra:
#         print(f'"{gotra}": [],')

# haha = {}
# c=0
haha = [""]
for a_thar in df["Thar"]:
    if pd.notnull(a_thar):
        haha.append(a_thar)
    else:
        print("")
with open("soome.txt","w", encoding="utf-8") as abbas:
    abbas.write(str(haha))
# print(All_Gotra)
# Iterate through the 'Thar' column
# thars_dict = {}

# Print the dictionary
# print(thars_dict)
