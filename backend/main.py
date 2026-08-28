# I <3 REST API

# -------------------------------------------------------------------------------------------#
#                                         Imports                                            #
# -------------------------------------------------------------------------------------------#

from fastapi import FastAPI
from fastapi.responses import JSONResponse
from pydantic import BaseModel
from fastapi.middleware.cors import CORSMiddleware
from yt_dlp import YoutubeDL
from fastapi.responses import FileResponse
from fastapi.concurrency import run_in_threadpool
import os
import threading
import time
import hashlib
import random
import bcrypt
import instaloader
import shutil

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # spicy setting
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# download dir for youtube
downloadDir = "downloads_youtube"
if os.path.exists(downloadDir) == False:
    os.mkdir(downloadDir)

# download dir for instagram
downloadDirInsta = "downloads_instagram"
if os.path.exists(downloadDirInsta) == False:
    os.mkdir(downloadDirInsta)

# download dir for tiktok
downloadDirTikTok = "downloads_tiktok"
if os.path.exists(downloadDirTikTok) == False:
    os.mkdir(downloadDirTikTok)

downloadDirs = ["downloads_youtube", "downloads_instagram", "downloads_tiktok"]


# -------------------------------------------------------------------------------------------#
#                                     API calls - Youtube                                    #
# -------------------------------------------------------------------------------------------#


class youtubeConvert(BaseModel):
    url: str
    format: str
    resolution: str | None = None


class youtubeContentRequest(BaseModel):
    filename: str


@app.post("/api/youtube/convert")
async def convertVideo(payload: youtubeConvert):

    uniqueHash = generateHash()
    ydl_common_options = {
        "outtmpl": os.path.join(downloadDir, f"%(title)s_{uniqueHash}.%(ext)s"),
        "postprocessor_cleanup": True,
        "rm_cache_dir": True,
        "no_cache_dir": True,
        "cachedir": False,
        "nopart": True,
        "noplaylist": True,
        "socket_timeout": 30,
        "retries": 10,
        "fragment_retries": 10,
        "extractor_args": {
            "youtube": {
                # "player_client": ["mweb", "ios", "web"],
                "player_client": ["tv", "android", "web"],
            }
        },
        "http_chunk_size": 10485760,
    }

    if payload.format == "mp3":
        ydl_opts = {
            **ydl_common_options,
            "format": "bestaudio/best",
            "postprocessors": [
                {
                    "key": "FFmpegExtractAudio",
                    "preferredcodec": "mp3",
                    "preferredquality": "192",
                }
            ],
        }

    elif payload.format == "mp4":
        resolution = payload.resolution or "best"
        ydl_opts = {
            **ydl_common_options,
            "format": f"bestvideo[height<={resolution}]+bestaudio/best[height<={resolution}]/best",
            "merge_output_format": "mp4",
        }

    try:
        with YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(payload.url, download=True)
            filename = ydl.prepare_filename(info)
            if filename is None:
                raise ValueError("Filename could not be determined.")
            if payload.format == "mp3":
                filename = filename.rsplit(".", 1)[0] + ".mp3"
            cleanName = os.path.basename(filename)

        return JSONResponse(
            status_code=200,
            content={
                "status": "success",
                "message": "Download complete",
                "filename": cleanName,
            },
        )
    except Exception as e:
        print("Error while downloading: ", e)
        return JSONResponse(
            status_code=500, content={"status": "error", "message": str(e)}
        )


@app.post("/api/youtube/download")
def downloadFile(payload: youtubeContentRequest):
    filePath = os.path.join(downloadDir, payload.filename)
    if os.path.exists(filePath):
        return FileResponse(
            path=filePath,
            status_code=200,
            filename=payload.filename,
            media_type="application/octet-stream",
        )
    else:
        return JSONResponse(
            status_code=404, content={"status": "error", "message": "File not found!"}
        )


@app.delete("/api/youtube/delete")
async def deleteFile(payload: youtubeContentRequest):
    filePath = os.path.join(downloadDir, payload.filename)
    try:
        if os.path.exists(filePath):
            os.remove(filePath)
            return JSONResponse(status_code=200, content={"status": "deleted"})
        else:
            return JSONResponse(status_code=404, content={"status": "not found"})
    except Exception as e:
        return JSONResponse(
            status_code=500, content={"status": "error", "message": str(e)}
        )


# -------------------------------------------------------------------------------------------#
#                                   API calls - Instagram                                    #
# -------------------------------------------------------------------------------------------#


class InstagramRequest(BaseModel):
    url: str
    type: str


class InstagramFilesRequest(BaseModel):
    filename: str


@app.post("/api/instagram/convert")
async def convertInstagramContent(payload: InstagramRequest):
    print("Payload:", payload)

    if payload.type == "video":
        loader = instaloader.Instaloader(
            download_comments=False,
            download_geotags=False,
            download_pictures=False,
            download_video_thumbnails=False,
            download_videos=True,
            save_metadata=False,
            post_metadata_txt_pattern="",
        )
    elif payload.type == "picture":
        loader = instaloader.Instaloader(
            download_comments=False,
            download_geotags=False,
            download_pictures=True,
            download_video_thumbnails=False,
            download_videos=False,
            save_metadata=False,
            post_metadata_txt_pattern="",
        )
    else:
        return JSONResponse(
            status_code=400,
            content={"status": "error", "message": "invalid content type"},
        )

    contentURL = payload.url
    shortCode = contentURL.split("/")[-2]
    fileNames = []

    try:
        post = instaloader.Post.from_shortcode(
            context=loader.context, shortcode=shortCode
        )

        if post.typename == "GraphSidecar":
            for index, node in enumerate(post.get_sidecar_nodes(), start=1):
                if payload.type == "video":
                    fileExt = ".mp4"
                    contentID = f"instagram_video_{index}_{generateHash()}"
                    fileURL = node.video_url
                else:
                    fileExt = ".jpg"
                    contentID = f"instagram_picture_{index}_{generateHash()}"
                    fileURL = node.display_url

                filePath = os.path.join(downloadDirInsta, contentID)
                loader.download_pic(
                    filename=filePath, url=fileURL, mtime=post.date_local
                )
                fileNames.append(contentID + fileExt)
        else:
            if payload.type == "video":
                fileExt = ".mp4"
                contentID = f"instagram_video_{generateHash()}"
                fileURL = post.video_url
            else:
                fileExt = ".jpg"
                contentID = f"instagram_picture_{generateHash()}"
                fileURL = post.url

            filePath = os.path.join(downloadDirInsta, contentID)
            loader.download_pic(filename=filePath, url=fileURL, mtime=post.date_local)
            fileNames.append(contentID + fileExt)

        if len(fileNames) > 1:
            archiveHash = generateHash()
            archivePath = os.path.join(
                downloadDirInsta, f"instagram_content_{archiveHash}"
            )
            os.makedirs(archivePath, exist_ok=True)
            archiveName = f"instagram_{archiveHash}.zip"
            archiveFullPath = os.path.join(downloadDirInsta, archiveName)
            for fileName in fileNames:
                shutil.move(
                    os.path.join(downloadDirInsta, fileName),
                    os.path.join(archivePath, fileName),
                )

            shutil.make_archive(
                base_name=os.path.splitext(archiveFullPath)[0],
                format="zip",
                root_dir=archivePath,
            )

            shutil.rmtree(archivePath)
            return JSONResponse(
                status_code=200,
                content={
                    "status": "success",
                    "message": "download complete",
                    "filename": archiveName,
                },
            )
        else:
            return JSONResponse(
                status_code=200,
                content={
                    "status": "success",
                    "message": "download complete",
                    "filename": fileNames[0],
                },
            )

    except Exception as e:
        return JSONResponse(
            status_code=500, content={"status": "error", "message": str(e)}
        )


@app.post("/api/instagram/download")
async def downloadInstagramContent(payload: InstagramFilesRequest):
    filePath = os.path.join(downloadDirInsta, payload.filename)
    if os.path.exists(filePath):
        media_type = (
            "application/zip"
            if filePath.endswith(".zip")
            else "application/octet-stream"
        )
        return FileResponse(
            path=filePath,
            status_code=200,
            filename=payload.filename,
            media_type=media_type,
        )
    else:
        return JSONResponse(
            status_code=404, content={"status": "error", "message": "File not found!"}
        )


@app.delete("/api/instagram/delete")
async def deleteInstagramContent(payload: InstagramFilesRequest):
    filePath = os.path.join(downloadDirInsta, payload.filename)
    try:
        if os.path.exists(filePath):
            os.remove(filePath)
            return JSONResponse(status_code=200, content={"status": "deleted"})
        else:
            return JSONResponse(
                status_code=404, content={"status": "error", "message": "not found"}
            )
    except Exception as e:
        return JSONResponse(
            status_code=500, content={"status": "error", "message": str(e)}
        )


# -------------------------------------------------------------------------------------------#
#                                   API calls - TikTok                                       #
# -------------------------------------------------------------------------------------------#
class tiktokConvertRequest(BaseModel):
    url: str


class tiktokDownloadRequest(BaseModel):
    filename: str


@app.post("/api/tiktok/convert")
async def convertTiktokContent(payload: tiktokConvertRequest):
    filePath = os.path.join(
        downloadDirTikTok, "%(title)s_" + generateHash() + ".%(ext)s"
    )

    ydl_opts = {
        "outtmpl": filePath,
        "format": "bestvideo+bestaudio/best",
        "merge_output_format": "mp4",
        "noplaylist": True,
        "socket_timeout": 30,
        "retries": 10,
        "fragment_retries": 10,
        "rm_cache_dir": True,
        "no_cache_dir": True,
        "http_headers": {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36",
            "Accept-Language": "en-US,en;q=0.9",
        },
    }

    try:
        with YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(payload.url, download=True)
            filename = ydl.prepare_filename(info)
            cleanName = os.path.basename(filename)
            return JSONResponse(
                status_code=200,
                content={
                    "status": "success",
                    "message": "Download complete",
                    "filename": cleanName,
                },
            )
    except Exception as e:
        return JSONResponse(
            status_code=500, content={"status": "error", "message": str(e)}
        )


@app.post("/api/tiktok/download")
def downloadkTikTokContent(request: tiktokDownloadRequest):
    filePath = os.path.join(downloadDirTikTok, request.filename)

    print(filePath)

    if os.path.exists(filePath):
        return FileResponse(
            path=filePath,
            status_code=200,
            filename=request.filename,
            media_type="application/octet-stream",
        )
    else:
        return JSONResponse(
            status_code=404, content={"status": "error", "message": "File not found!"}
        )


@app.delete("/api/tiktok/delete")
async def deleteTiktokContent(request: tiktokDownloadRequest):
    filePath = os.path.join(downloadDirTikTok, request.filename)

    try:
        if os.path.exists(filePath):
            os.remove(filePath)
            return JSONResponse(status_code=200, content={"status": "deleted"})
        else:
            return JSONResponse(
                status_code=404,
                content={"status": "error", "message": "File not found"},
            )
    except Exception as e:
        return JSONResponse(
            status_code=500, content={"status": "error", "message": str(e)}
        )


# -------------------------------------------------------------------------------------------#
#                                    Server health check                                     #
# -------------------------------------------------------------------------------------------#
@app.get("/api/ping")
def ping():
    return JSONResponse(
        status_code=200, content={"status": "ok", "message": "server is alive"}
    )


# -------------------------------------------------------------------------------------------#
#                                    Garbage collector                                       #
# -------------------------------------------------------------------------------------------#
# on set interval delete all files / leftovers in downloads folder


def deleteGarbage():
    while True:
        startInt = time.time()
        endInt = startInt - 30 * 60

        for downloadDir in downloadDirs:
            if not os.path.exists(downloadDir):
                continue

            filesList = os.listdir(downloadDir)

            for file in filesList:
                if file == ".gitkeep":
                    continue

                filePath = os.path.join(downloadDir, file)
                if os.path.isfile(filePath):
                    if os.path.getatime(filePath) < endInt:
                        try:
                            os.remove(filePath)
                            print(f"Deleted old file: {filePath}")
                        except Exception as e:
                            print(f"Error deleting {filePath}: {e}")

        time.sleep(600)


# start new thread
threading.Thread(target=deleteGarbage, daemon=True).start()


# -------------------------------------------------------------------------------------------#
#                                     Helper functions                                       #
# -------------------------------------------------------------------------------------------#


def generateHash():
    uniqueHash = hashlib.sha1(str(random.random()).encode()).hexdigest()[:8]
    return uniqueHash


def hashPassword(password: str) -> str:
    passwordBytes = password.encode("utf-8")
    salt = bcrypt.gensalt()
    hashed = bcrypt.hashpw(passwordBytes, salt)
    return hashed.decode("utf-8")


def checkPassword(loginPassword, storedPassword):
    loginPasswordBytes = loginPassword.encode("utf-8")
    storedPasswordBytes = storedPassword.encode("utf-8")
    return bcrypt.checkpw(
        password=loginPasswordBytes, hashed_password=storedPasswordBytes
    )
