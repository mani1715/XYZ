# Fetal Health Risk Assessment scene credits

Fetal Health Risk Assessment serves five short, silent video loops and matching WebP stills from its own static directory. They illustrate the research interface. The people shown have no connection to the accounts, assessments or predictions in the application. The ultrasound is an illustrative stock clip. It cannot be used to interpret a result.

## Footage

The source videos are available under the [Pexels License](https://www.pexels.com/license/). The edits include cropping, scaling, looping, removing audio and creating stills. The administrator scene is also mirrored. The edits isolate the fetal face from the monitor and its text in the 3D ultrasound scene. The app adds a separate perspective lighting effect to the other four views.

|Location|Creator|Original footage|
|---|---|---|
|Sign-in · Mother|Alexander Mass|[Pregnancy at sunset](https://www.pexels.com/video/pregnant-woman-in-sundress-at-sunset-33126110/)|
|Sign-in · 3D ultrasound|MART PRODUCTION|[3D ultrasound on a monitor](https://www.pexels.com/video/image-of-a-baby-in-the-ultrasound-machine-monitor-7089948/)|
|Sign-in · Baby|William Fortunato|[Newborn close-up](https://www.pexels.com/video/close-up-video-of-a-baby-6391719/)|
|Doctor · Dashboard|RDNE Stock project|[Mother and newborn](https://www.pexels.com/video/a-mother-touching-her-baby-s-face-6849030/)|
|Admin · User accounts|Ivan S|[Stethoscope and laptop](https://www.pexels.com/video/close-up-view-of-a-person-putting-down-his-stethoscope-while-using-a-laptop-5030431/)|

## Rebuilding the loops

The compiled application includes all five scenes. Rebuilding the frontend or deploying the application uses the existing static files.

To recreate the clips, place the full-resolution originals from the links above in a separate folder and name each file with its numeric Pexels ID followed by `.mp4`. Run `python prepare_media.py path/to/originals` from the project root with FFmpeg installed. The optional `--ffmpeg` argument accepts an executable path. The encoder needs libvpx-vp9 and WebP support. The script replaces the five WebM and five WebP files under `static`.

The perspective effect uses [Three.js](static/Three-LICENSE.txt). Playback and graphics run on the device. No account or assessment data is sent to media providers.

