import re
import json
import os



class NepaliDictionary:
    def nepali_dictionary():
        # Get the absolute path of the current script's directory
        current_dir = os.path.dirname(os.path.abspath(__file__))

        # Construct the file path to test.json
        file_path = os.path.join(current_dir, "baukodosh.json")

        # Load the JSON data from the file
        with open(file_path, "r", encoding="utf-8") as file:
            data = json.load(file)
        return data[1]
        # return len(data)


print(NepaliDictionary.nepali_dictionary())
# 123371
# GPT had around 50,257 words