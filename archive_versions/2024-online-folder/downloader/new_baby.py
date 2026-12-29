import httpx
import re
from typing import Dict, Any, Union
from bs4 import BeautifulSoup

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


async def main():
    mydict = await get_media_content("2819080740274517106")
    videos = [
            item["url"] for item in mydict["media"]["videos"] if "url" in item
        ]
    photos = mydict['media']['images']
    username = mydict['name']
    upload_time = mydict['time']
    just_desc = mydict['caption']
    tags = mydict['tags']
    tags = '#'+' #'.join(tags.split(', '))
    full_caption = f"{username} | {upload_time} \n\n {just_desc} \n\n {tags}"
    # download_list = videos+photos
    print(videos)
    # print(full_caption)

import asyncio
asyncio.run(main())
