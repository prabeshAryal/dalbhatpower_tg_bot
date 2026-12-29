import json
from fuzzywuzzy import fuzz


def search_keys(json_data, key):
    """
    Search for keys in the JSON data and return associated values.

    Args:
    - json_data: JSON data (dictionary)
    - key: Key to search for

    Returns:
    - List of values associated with the matching key
    """
    values_found = []
    for k, v_list in json_data.items():
        if fuzz.partial_ratio(k, key) >= 80:
            values_found.extend(v_list)
    return values_found


def search_values(json_data, value):
    """
    Search for values in the JSON data.

    Args:
    - json_data: JSON data (dictionary)
    - value: Value to search for

    Returns:
    - List of keys containing the value
    """
    keys_containing_value = []
    for k, v_list in json_data.items():
        for v in v_list:
            if fuzz.partial_ratio(v, value) >= 80:
                keys_containing_value.append(k)
                break  # Assuming we need to find each key only once
    return keys_containing_value


def get_contents(json_data, query):
    """
    Retrieve contents based on the query.

    Args:
    - json_data: JSON data (dictionary)
    - query: Query to retrieve contents

    Returns:
    - Dictionary containing matching keys and their values
    """
    contents = {}
    for k, v_list in json_data.items():
        if k == query or query in v_list:
            contents[k] = v_list
    return contents


# Example usage:
with open("all_gotra‌_nep.json", "r", encoding="utf-8") as file:
    json_data = json.load(file)

# # Search for keys - thars of gotra
# keys = search_keys(json_data, "आत्रेय")
# print("Keys found:", keys)

# # Search for values gotra from thar
# values = search_values(json_data, "थापा")
# print("Keys containing value:", values)

# # Get contents | all possible gotra and thars
# contents = get_contents(json_data, "थापा")
# print("Contents:", contents)


keys = search_keys(json_data, "अत्री")
print("Keys found:", keys)
