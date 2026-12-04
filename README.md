# SkyFlight

**A 2D computer graphics animation written in C++ and OpenGL.** SkyFlight animates an airplane from a city skyline toward green foothills and mountains. OpenGL draws the whole scene from 2D primitives. FreeGLUT is used only to create the cross-platform window and provide keyboard, mouse, and timer events.

> SkyFlight is a visual learning project. It demonstrates 2D translation, rotation, parallax, and frame-by-frame updates; it does not simulate aerodynamics.

## Features

- Gradient sky, sun or moon, drifting clouds, city skyline, foothills, mountains, trees, and scrolling ground
- Airplane assembled from OpenGL polygons, ellipses, circles, and lines
- Smooth airplane movement, gentle bobbing, and rotating propeller
- Continuous wrap-around flight and multi-speed parallax
- Clickable pause, reset, speed, and day/night controls
- Keyboard controls and resizable window
- Fullscreen mode with `F11`
- No downloaded artwork: the scene is drawn with OpenGL primitives

## Tools and libraries

- **C++17** stores the animation state and updates positions over time.
- **OpenGL** draws the airplane and every background layer.
- **FreeGLUT** provides the window, input events, and frame timer. It does not draw the scene.
- **CMake** configures the build.

## Requirements

- Windows 10/11 or Linux
- A C++17 compiler
- CMake 3.16 or newer
- OpenGL development headers and a compatible graphics driver
- FreeGLUT development files

### Windows setup with MSYS2

Install MSYS2 and open its **UCRT64** terminal. Install the compiler, CMake, and FreeGLUT packages:

```bash
pacman -S --needed mingw-w64-ucrt-x86_64-gcc mingw-w64-ucrt-x86_64-cmake mingw-w64-ucrt-x86_64-freeglut
```

In the UCRT64 terminal, go to the project folder and build:

```bash
cd /c/Users/Lenovo/Pallavi/cg
cmake -S . -B build -G "MinGW Makefiles"
cmake --build build --config Release
./build/SkyFlight.exe
```

### Linux setup (Debian/Ubuntu)

Install the compiler and graphics development packages:

```bash
sudo apt update
sudo apt install build-essential cmake freeglut3-dev libgl1-mesa-dev
```

Build and run from the project folder:

```bash
cmake -S . -B build
cmake --build build -j
./build/SkyFlight
```

## Controls

| Action | Control |
| --- | --- |
| Pause / resume | `Space` or the on-screen button |
| Increase / decrease speed | `Up` / `Down`, `+` / `-`, or the on-screen buttons |
| Reset flight | `R` or the on-screen button |
| Toggle day/night | `N` or the on-screen button |
| Toggle fullscreen | `F11` |
| Quit | `Esc` or close the window |

Flight speed ranges from 0.2x to 3.0x. The window can be resized while keeping the scene's proportions.

## Project structure

```text
cg/
├── src/
│   └── main.cpp       # OpenGL scene, airplane, controls, and animation loop
├── CMakeLists.txt     # C++ and OpenGL build configuration
├── README.md          # Setup and usage
└── .gitignore
```

## Graphics concepts demonstrated

- **Translation:** the airplane and clouds change position over time.
- **Rotation:** the propeller rotates around the airplane's nose.
- **Frame updates:** elapsed time keeps movement smooth across frame rates.
- **Parallax:** clouds, city, mountains, trees, and ground move at different rates.
- **Compositing:** simple OpenGL primitives combine into the airplane and landscape.
- **Event-driven interaction:** FreeGLUT input events control the animation.

## License

MIT. See [LICENSE](LICENSE).
