import requests

# rs = requests.get("https://www.picuki.com")

rs = requests.post("https://www.picuki.com/")
rs.headers.update(
{
    "Host": "www.picuki.com",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8,application/signed-exchange;v=b3;q=0.7",
    "User-Agent": "Mozilla/5.0 (X11; Ubuntu; Linux x86_64; rv:109.0) Gecko/20100101 Firefox/114.0",
}
)
rs = requests.get("https://www.picuki.com/profile/prabesharyalnp")
print(rs)


# import requests
# import json

# # Set the URL and data
# # url = "https://www.picuki.com"
# # data = {
# #     "query": "https://www.instagram.com/p/C7cLDUYNaXJ/?igsh=M2MxYW9ndGRtMDhx",
# #     "type": "search_api",
# # }

# # Send the POST request
# response = requests.get('https://www.picuki.com/media/3264354687816818553')
# # link = response.headers["Location"]
# # Check the response status code
# if response.status_code == 200:
#     # Parse the JSON response
#     # result = response.json()
#     print(response.content)
#     with open('hehe.html','wb') as hehe:
#         hehe.write(response.content)
# else:
#     print("Error:", response.status_code)
