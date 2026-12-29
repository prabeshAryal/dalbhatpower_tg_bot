import os

from rich.panel import Panel
from bs4 import BeautifulSoup
from rich.console import Console
from aiohttp import ClientSession
from typing import Dict, Union, Optional, Any, Tuple
import asyncio, random, re, aiofiles, json, os, logging
from rich.progress import (
    Progress,
    SpinnerColumn,
    BarColumn,
    TextColumn,
    DownloadColumn,
    TransferSpeedColumn,
    TimeRemainingColumn,
)
from colorama.ansi import Fore as col


async def compareLength(targetDir: str, currentLength: int) -> Union[str, bool]:
    """compare content length before iterate chunk to check alrdy downloaded or not.
    in general, different file size == different content.

    test with 2k+ of files it fastly: -0.2 sec, and average: -1.5 sec.
    dpend the CPU machine.

    :param str targetDir: dir target to iterate.
    :param int currentLength: current length before downloaded.
    :return bool
    """

    async def compare(file: str) -> Tuple[str, int]:
        return (file, await asyncio.to_thread(os.path.getsize, file))

    recursSize = await asyncio.gather(
        *map(lambda x: compare(f"{targetDir}/{x}"), os.listdir(targetDir))
    )
    for file, size in recursSize:
        if size == currentLength:
            return file
        else:
            continue
    return False


def get_valid_filename(url: str) -> Union[None, str]:
    """noway for getting pretty filename, bcs one post have multiple media.
    it's skipped if url doesn't match.

    :param str url: raw content url.
    :return str: _description_
    """
    if basename := re.search(r"^https?\:\/\/[^<]+\/q\/(?P<filename>[^\"].*?)\|\|", url):
        basename = list(basename.groupdict().get("filename")[:25])
        random.shuffle(basename)
        return "".join(basename)

    print(f"ValueError: Cannot find spesific name from url: {url}, skipped!")
    return None


async def _downloadContent(url) -> None:
    """content downloader -
    it will create new folder based suplied username or as default `picuki_media`.

    :kwrags.url: str: target url.
    :kwargs.username: str/optional: username for create new folder.
    :kwargs.type: str: the type media want to downloaded.
    """
    urlContent = url
    assert urlContent is not None, "stopped, nothing url to download!"

    output = os.path.join(os.getcwd(),'downloads')

    """
    create new folder based media type.
    """
    if not os.path.exists(output):
        os.mkdir(output)
        print(f"New folder created in: {output}")

    filename = os.path.join(
        f"{output}/", get_valid_filename(
            urlContent
        )
    )
    if not filename:
        return filename

    """there's no best way to check file alredy downloaded or not, 
    cause filename always generated randomly. 
    """        
    async with ClientSession(headers={
            "User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/114.0.0.0 Safari/537.36"
        }) as session:
        async with session.get(urlContent) as response:
            """
            no extname in url, stoped if cannot find it on headers.
            """
            extension = response.headers.get('Content-Type')
            if not extension:
                print(f"{col.RED}ValueError: Cannot get mimetype of content: {urlContent}{col.RESET}")
                return

            filename = "{}.{}".format(filename, extension.split('/')[-1])
            currentLength = int(response.headers.get('content-length', 0))
            if (downloaded := await compareLength(
                os.path.dirname(filename),
                currentLength
            )):
                print(f"Skip:: {col.YELLOW}{os.path.basename(filename)}{col.RESET}, Already Downloaded! as {col.GREEN}{downloaded}")
                return

            if not os.path.exists(filename):
                async with aiofiles.open(filename, "wb") as f:
                    with Progress(
                        SpinnerColumn(speed=1.5),
                        TextColumn("[green] Downloading..", justify="right"),
                        BarColumn(),
                        "[progress.percentage]{task.percentage:>3.0f}%",
                        DownloadColumn(
                            binary_units=False
                        ),
                        TransferSpeedColumn(),
                        TimeRemainingColumn(),
                        console=Console(),
                        transient=True
                    ) as progress:
                        task = progress.add_task("[green] Downloading..", total=currentLength)
                        async for content in response.content.iter_chunks():
                            await f.write(
                                content[0]
                            )
                            progress.update(
                                task, advance=len(content[0])
                            )
                        await f.close()
                        progress.stop()
                return filename
                # Console().print(f"[green] Completed..saved as: [blue]{filename}[reset]")
            else:
                # Console().print(f"[green] SKipping.. [blue]{filename} [green] file exist![reset]")
                return filename

url = "https://cdn1.picuki.com/hosted-by-instagram/q/0exhNuNYnjBGZDHIdN5WmL9I2Pk2GAlRNucaS7j0nyZiNxIsbHWB58ltwdKg||DlyIg1gASuSYzxj4IgiWVpZDj1zOEffQb2MRTtX76yaVufN0jZh8pVhkLgzLXQdZnOp98AlUwmYdS8ISqYvAajK9q8aoaWtKGdS5GLPKuIe3zkG||JHqXqx0hJci4aaJzkXg||8IOKj518Wo1eRh48pvlpDk1U||zzb5dSppZ7UIIC05Qk2rjltTO||NmgNL0pQUTWbt9bgr9E11HPNVhQZ2kDhRKo5chtT1BO0v0th4rMPsaSoAZogitk||6Yn5bn9eUzhYsSFCorKts3SZZmSRxVRGzzbV1qW6V9os9MTBY||yYCI2||mQSRS5f4UoRCXkUcCfiLAQaFeffu.mp4"
print(asyncio.run(_downloadContent(url)))
