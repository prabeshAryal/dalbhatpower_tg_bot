import re
import asyncio
import httpx
import re
from typing import Dict, Any, Union
from bs4 import BeautifulSoup
import os, requests, json
from loader import Loader
import secrets
import string

class url_to_media_ID(object):
    def __init__(self, url) -> None:
        self.url = url
        self.insta_regex = (
            r"(https?:\/\/(?:(www|m)\.)?instagram\.com\/(p|reel(s)?)\/([^/?#&\s]+))"
        )

    def base64_to_base10(self, shortcode: str) -> int:
        """
        Convert a base64 encoded string to a base10 integer.

        Args:
        shortcode (str): The base64 encoded string.

        Returns:
        int: The decoded base10 integer.
        """
        base64_chars = (
            "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789-_"
        )
        base10_id = 0

        for char in shortcode:
            base10_id = base10_id * 64 + base64_chars.index(char)

        return base10_id

    def extract_instagram_media_id(self) -> int:
        """
        Extract and convert the Instagram media ID from a given URL.

        Args:
        url (str): The Instagram URL to extract the media ID from.
        pattern (raw) : The pattern of instagram regex

        Returns:
        int: The media ID.
        """

        # Extract only Required URL
        required_url = re.search(self.insta_regex, self.url)
        if required_url:
            required_url = required_url.group(0)
        else:
            return False
        # Extract the shortcode from the URL
        parts = required_url.split("/")
        shortcode = parts[-2] if parts[-1] == "" else parts[-1]

        # Convert the base64 shortcode to base10 media ID
        media_id = self.base64_to_base10(shortcode)

        return media_id


async def get_media_content(media_id: str) -> Union[Dict[str, Any], None]:
    base_url = "https://www.picuki.com"
    headers = {
        "Host": "www.picuki.com",
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8,application/signed-exchange;v=b3;q=0.7",
        "User-Agent": "Mozilla/5.0 (X11; Ubuntu; Linux x86_64; rv:109.0) Gecko/20100101 Firefox/114.0",
    }

    async with httpx.AsyncClient() as client:
        response = await client.get(
            f"{base_url}/media/{media_id}", headers=headers, timeout=10
        )

        if response.status_code != 200:
            return None

        data: Dict[str, Any] = {"media": {}}
        page = response.text

        # Using BeautifulSoup if regex fails to find information

        soup = BeautifulSoup(page, "html.parser")

        # Using regex to extract media information
        if media_info := re.search(
            r"(?<=photo-nickname\">).*?\">(?P<name>[^>].*?)(?=</)[\s\S]*?(?<=photo-time\">)(?P<time>[^>].*?)(?=</)[\s\S]*?(?<=photo-description\">)(?P<caption>[\s\S]*?)(?=\s+(<a|</div>))",
            page,
        ):
            media_info = media_info.groupdict()
            if tags := re.findall(
                r"href=\"https?:\/\/(?:www\.)?picuki\.com\/tag\/([^>]*)\"", page
            ):
                media_info.update({"tags": ", ".join(tags)})

            if like := re.search(
                r"(?<=icon-thumbs-up-alt\">)(?P<likes_count>[^\"].*?)(?=\<\/span>)[\s\S]*(?<=commentsCount\">)(?P<comments_count>[^\<].*?)(?=\<\/span>)",
                page,
            ):
                data.update(like.groupdict())
            data.update(media_info)
        else:
            if media_info := soup.find("div", class_="single-profile-info"):
                data.update(
                    dict(
                        zip(
                            (
                                "username",
                                "time",
                                "caption",
                                "like_count",
                                "comments_count",
                            ),
                            (
                                media_info.find(class_=i).text.strip()
                                for i in (
                                    "single-photo-nickname",
                                    "single-photo-time",
                                    "single-photo-description",
                                    "icon-thumbs-up-alt",
                                    "icon-chat",
                                )
                            ),
                        )
                    )
                )

        # Extracting video URLs
        videos_list = []
        if html_video := re.findall(r"(\<video[\s\S]*?\<\/video)", page):
            for vid in html_video:
                if video := re.search(
                    r"(?:\<video[^>]+?poster\=\"(?P<thumbnail>[^<]*?)\"[\s\S]*src\=\"(?P<url>[^<]*?))\"",
                    vid,
                ):
                    videos_list.append(video.groupdict())
        else:
            for vid in soup.find_all("video"):
                video_data = {
                    "thumbnail": vid.attrs.get("poster"),
                    "url": vid.find("source").attrs.get("src"),
                }
                if video_data not in videos_list:
                    videos_list.append(video_data)

        # Extracting image URLs
        images_list = []
        if html_image := re.findall(r"<img[^\"]src\=\"([^<]*?)\"", page):
            images_list.extend(list(filter(None, html_image)))
        else:
            images_list.extend(
                list(
                    filter(
                        None, map(lambda x: x.attrs.get("src"), soup.find_all("img"))
                    )
                )
            )

        data["media"].update({"videos": videos_list, "images": images_list})

        if len(data) > 1:
            return data
        return None


# Example usage
# url = "https://www.instagram.com/reel/C7ndJLFywBS/?igsh=MTRvNHI0ejh6bTRnYg=="
# media_id = url_to_media_ID(url).extract_instagram_media_id()
# print(f"Extracted Media ID: {media_id}")


def initiate_ig_picuki(link):
    media_id = url_to_media_ID(link).extract_instagram_media_id()
    if media_id == False:
        return 'invalid_url'
    json = asyncio.run(get_media_content(media_id))
    if json == None:
        return 'post_not_found'
    return json


class ig_dlp(object):
    """An Instagram Downloader Module You Can't Ignore

    usage:
    ig_dlp(link) : returns bool, caption, filepath_list
    Type = Post-Video, Post-Image, Carousel, Public-Story, None"""

    def __init__(self, link) -> None:
        self.link = link

    def download_media(self, downloadType, url):
        try:
            response = requests.get(url)
            response.raise_for_status()

            filename = (
                "".join(secrets.choice(string.ascii_letters) for _ in range(10))
                + (".mp4" if downloadType == 'video' else '.jpeg')
            )
            download_path = os.path.join("downloads", filename)

            # Create the 'downloads' directory if it doesn't exist
            os.makedirs("downloads", exist_ok=True)

            with open(download_path, "wb") as file:
                file.write(response.content)
            return os.path.join(os.getcwd(), download_path)

        except requests.exceptions.RequestException as e:
            print("Error:", e)
            raise FileNotFoundError

    def here_we_download(self, downloadType, all_links):
        filepath = []
        for media_link in all_links:
            file = self.download_media(downloadType, media_link)
            filepath.append(file)
        return filepath

    def download(self):
        try:
            with Loader("Requesting API....", "API Response Received✅"):
                mydict = initiate_ig_picuki(url)
                # print(mydict)
            if mydict != "invalid_url" and mydict != "post_not_found":
                videos = [item["url"] for item in mydict["media"]["videos"] if "url" in item]
                photos = mydict['media']['images']
                # set1 = set(photos)
                # photos = list(set1.difference(videos))
                username = mydict['name']
                upload_time = mydict['time']
                just_desc = mydict['caption']
                if 'tags' in mydict:
                    tags = "#" + " #".join(mydict["tags"].split(", "))
                else:
                    tags = '@dalbhatpowerbot'
                CAPTION = f"{username} | {upload_time} \n\n {just_desc} \n\n {tags}"
                # download_list = videos+photos
                downloaded = []
                if len(videos) >= 1:      
                    with Loader(
                        f"Downloading {len(videos)} Videos",
                        f"Downloaded {len(videos)} Videos ✅",
                    ):
                        downloaded += self.here_we_download('video', videos)
                if len(photos)>=1:
                    with Loader(
                        f"Downloading {len(photos)} Images",
                        f"Downloaded {len(photos)} Images ✅",
                    ):
                        downloaded += self.here_we_download("image", photos)
                return 'post', CAPTION, downloaded
            else:
                print("\nAPI responded failure: " + str(mydict))
                return False, None, []
        except Exception as e:
            print(e)
            return False, None, []


# url = "https://www.instagram.com/p/C7rosDCSrkn/?utm_source=ig_web_copy_link" #pass mixed
# url = "https://www.instagram.com/reel/C7R2JRBg-C3/?utm_source=ig_web_copy_link"  # Error: 403 Client Error: Forbidden for url: https://cdn1.picuki.com/hosted-by-instagram/q/0exhNuNYnj
# url = "https://www.instagram.com/reel/C6arhdPKTqw/?utm_source=ig_web_copy_link"  # Error: 403 Client Error: Forbidden for url: https://cdn1.picuki.com/hosted-by-instagram/q/0exhNuNYnjBGZDHIdN5WmL9I2Pk2GAlRNucaS7j0nyZiNxIsbHWB58ltwdKg%7C%7CDlyIg1gASuSYzxj4IgiWVpZDj1zOEffQb2MRTtX76yaVufN0jZh8pVhkLgzLXQdZnOp98AlUwmYdS8ISqYvAajK9q8aoaWtKGdS5GLPKuIe3zkG%7C%7CJHqXqx0hJci4aaJzkXg%7C%7C8IOKj518Wo1eRh48pvlpDk1U%7C%7Czzb5dSppZ7UIIC05Qk2rjltTO%7C%7CNmgNL0pQUTWbt9bgr9E11HPNVhQZ2kDhRKo5chtT1BO0v0th4rMPsaSoAZogitk%7C%7C6Yn5bn9eUzhYsSFCorKts3SZZmSRxVRGzzbV1qW6V9os9MTBY%7C%7CyYCI2%7C%7CmQSRS5f4UoRCXkUcCfiLAQaFeffu.mp4
# url = "https://www.instagram.com/p/C7j371uoUzg/?utm_source=ig_web_copy_link" - passes post carousel only vids
# url = "https://www.instagram.com/p/C7lp4YByAq-/?utm_source=ig_web_copy_link" # "passes mixed carousel"
# url = "https://www.instagram.com/p/C7rz-CLy0nU/?utm_source=ig_web_copy_link" #only imgs passed

# url = "https://www.instagram.com/reel/C6G1fHBRJaR/?utm_source=ig_web_copy_link"  # Forbidden for url:  reel



instance = ig_dlp(url)
check, caption, filelist = instance.download()
print(check)
print(caption)
print(filelist)
