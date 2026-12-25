<div align="center">

# photos-to-3d

**An agent skill that turns phone photos of a real object into a 3D model in Blender,<br>checks it against your photos, and gives you a small web page you can spin.**

[![GitHub stars](https://img.shields.io/github/stars/iamgenechua/photos-to-3d?style=flat-square)](https://github.com/iamgenechua/photos-to-3d/stargazers)
[![check](https://img.shields.io/github/actions/workflow/status/iamgenechua/photos-to-3d/check.yml?branch=main&style=flat-square&label=check)](https://github.com/iamgenechua/photos-to-3d/actions/workflows/check.yml)
[![MIT license](https://img.shields.io/badge/license-MIT-555555?style=flat-square)](LICENSE)

<code>npx skills add iamgenechua/photos-to-3d</code>

<br>

<img src="docs/build.webp" width="420" alt="A camera being rebuilt in 3D from phone photos: photos are matched and placed, then each part is built and checked against them">

</div>

## Photo on the left, model on the right

![Close-up of keyboard arrow keys, photo beside 3D model](docs/photo-vs-model.jpg)

Phone scanning apps give you a melted version of your object: soft edges, smeared black plastic, unreadable text. This skill uses the scan only as a ruler. The agent works out where every photo was taken from, measures the object, and builds each part by hand in Blender, with real edges and real lettering.

## Try it

Put your photos in a folder and ask in plain words:

```text
Make this in 3D. The photos are in ~/Downloads/my camera
```

```text
Turn these photos of my helmet into something people can spin on my website.
```

```text
My scan came out all wobbly. Can you fix it? Photos are in ~/Desktop/shoe
```

The agent asks what the photos cannot show (is that logo raised or printed?), shows you an early rough shape, then adds parts, lettering, materials and wear.

## Install

Works with agents that read skills, such as Claude Code, Codex and Cursor:

```bash
npx skills add iamgenechua/photos-to-3d
```

As a Claude Code plugin:

```text
/plugin marketplace add iamgenechua/photos-to-3d
/plugin install photos-to-3d@photos-to-3d
```

By hand: copy `skills/photos-to-3d` into `~/.claude/skills/`.

### What you need

| | |
|---|---|
| **Blender** | 5.x. Free from [blender.org](https://www.blender.org/download/). The `blender` command must work in your terminal |
| **Python 3, Node and a C++ compiler** | On a Mac, `xcode-select --install` covers the compiler. The skill installs its own Python and web packages into `~/.cache/photos-to-3d` the first time |
| **A Mac, for scanning** | Scanning and background removal use Apple's built-in tools. Flat things such as books, boxes, panels and keyboards can skip the scan |
| **Google Chrome** | For checking the finished web page |

## Taking the photos

20 to 130 photos per object worked. What helps most:

1. Soft light, a plain matte surface, no flash.
2. Keep the object still and walk round it, once level and once looking down.
3. Turn it over and do it again, with a few photos of it on its side.
4. One straight-on photo of each face, and close-ups of every label and button.
5. Send the original files. Chat apps strip the lens data the skill needs.

The full list is in [capture.md](skills/photos-to-3d/references/capture.md).

## How it works

One pipeline with four stops. A script decides whether the agent may move on, from evidence on disk, and any change to the model makes old checks expire.

| Stage | What happens | It stops until |
|---|---|---|
| **Cameras** | Work out where each photo was taken from | Spots the solve never saw land in the right place |
| **Shape** | Measure, then block out the big forms | Sizes match, and the main shapes pass review |
| **Parts** | Every button, label, screw and scratch, from a checklist | Each part passes review, or is marked as a guess |
| **Web** | Shrink it and build the page | The finished page passes the same review |

**The builder does not grade its own work.** A fresh agent gets zoomed photo and model pairs and lists what differs. One or two pairs are altered on purpose, and a review that misses them is thrown out.

## What it was learned from

![Six 3D models: camera, DJ controller, bike helmet, keyboard, jiu-jitsu belt and book](docs/six-objects.jpg)

I rebuilt six of my own things this way, from 613 phone photos. The skill is what those builds taught, including the dead ends: three hours cleaning up a helmet scan before starting over, and nine keyboard photos that lined up perfectly one key too far to the side. The [pitfalls list](skills/photos-to-3d/references/pitfalls.md) goes from symptom to fix.

## Good to know

- **It is early.** The six models above were made before the skill was written. Since then a fresh agent has used it to build a rough keyboard, and the checks were tested on that.
- **It takes a while and uses a lot of tokens.** That rough keyboard took about 15 minutes of working time and 300,000 tokens. A finished object with lettering and wear takes much more.
- **Your photos decide the result.** A side you did not photograph is left plain or marked as a guess.
- **Tested on an Apple silicon Mac with Claude Code.** Linux and other agents should manage the flat route, but nobody has tried yet.
- **Not covered:** people, animals, plants, glass and other see-through things.

## Contributing

Tried it on something? Open an issue with one photo beside the model and what went wrong. That is how every rule in here got written.

## License

[MIT](LICENSE)
