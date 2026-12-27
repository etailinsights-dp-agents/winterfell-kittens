# Photos

One prepared copy of each of her photos. Nothing in this folder is published as it
is: `scripts/build_photos.py` makes the sized copies the pages show.

**This repo is public, and a photo taken at home can carry the home's coordinates.**
A photo goes through `prepare` before it is committed, never after:

```sh
python3 scripts/build_photos.py prepare ~/Downloads/IMG_4031.jpeg
# photos/kittens/img-4031.jpg: ready, 2000 by 1500 px, 412 KB
```

`prepare` turns the photo the right way up, scales it to 2000 px on its long edge,
removes the camera, place and editing data, and saves it under a lower-case name.
Rename the result to say who is in it, such as `kittens/orion-1.jpg`, then list it
under `photos` on the kitten's record in `_data/kittens.yml`. The first photo listed
is the kitten's own portrait.

The checks stop a pull request whose photo is too large or still carries such data.
By then the file is already public on its branch, so the check is a second look and
not the safeguard. The safeguard is to prepare first.

| Folder | Holds |
|---|---|
| `kittens/` | Kittens, up to 8 photos while a kitten is here and up to 3 once it is home |
