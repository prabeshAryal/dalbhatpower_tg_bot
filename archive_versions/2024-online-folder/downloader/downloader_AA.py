import os
import aiohttp
import aiofiles
import asyncio
import secrets
import string
from aiohttp import ClientSession


async def download_media(downloadType, url):
    retries = 3  # Number of retries
    retry_delay = 1  # Initial retry delay in seconds
    max_retry_delay = 30  # Maximum retry delay in seconds

    for _ in range(retries):
        try:
            # Generate a random filename
            filename = "".join(secrets.choice(string.ascii_letters) for _ in range(10))

            # Define the output folder
            output = os.path.realpath("downloads")
            if not os.path.exists(output):
                os.makedirs(output)

            # Define the media type folder
            media_folder = os.path.join(output, downloadType)
            if not os.path.exists(media_folder):
                os.makedirs(media_folder)

            # Define the full path to the file
            filename = os.path.join(media_folder, filename)

            # Make the request
            async with ClientSession() as session:
                async with session.get(url) as response:
                    # Check if the request was successful
                    if response.status != 200:
                        print(f"Received status code {response.status}, retrying...")
                        continue

                    # Get the file extension from the response headers
                    content_type = response.headers.get("Content-Type", "").split(";")[
                        0
                    ]
                    if not content_type:
                        print("Error: Cannot determine file extension.")
                        return None

                    # Append the file extension to the filename
                    filename += f".{content_type.split('/')[-1]}"

                    # Check if the file already exists
                    if os.path.exists(filename):
                        print(f"Skipping {filename}, file already exists.")
                        return filename

                    # Write the response content to the file
                    async with aiofiles.open(filename, "wb") as f:
                        async for chunk in response.content.iter_chunked(1024):
                            await f.write(chunk)

            # Return the filename if download is successful
            return filename

        except aiohttp.ClientError as e:
            print(f"Error downloading {url}: {e}")

            # Implement exponential backoff for retry delay
            await asyncio.sleep(retry_delay)
            retry_delay *= 2  # Double the retry delay
            retry_delay = min(
                retry_delay, max_retry_delay
            )  # Limit the maximum retry delay

    print(f"Failed to download {url} after {retries} retries.")
    return None

url = "https://cdn1.picuki.com/hosted-by-instagram/q/0exhNuNYnjBGZDHIdN5WmL9I2Pk2GAlRNucaS7j0nyZiNxIsbHWB58ltwdKg||DlyIg1gASuSYzth5o8uWF5ZZFN6NELeT7GKSjZU7a2cUefN0TNm8p9gk749JH0fbXam98ooVwmYdS8ISqYvAajK9q8aoaWtKGdS5GLPKuIe3zkG||JHqXqx0hJci4aaJzkXg||8IOKj518Wo1eRh48JvlpDk1U||zzb9lelJYiY78v3+gO2rjltTO||OUYff2p3UTWbt9bgr9E11HPNVhQZ2kDhRKo5chtT1BO0v0th4rMPsaSMF6h+88kUqKn9SXUwBnZRiAN9hZroonTKWlql83Fb2zDYlue3Vfd3ldjnY||yYCI2||mQSSSpePUoRCXkUcCfiLAQaFeffu.mp4"
haha = asyncio.run(download_media('video',url))
print(haha)
