cmake_minimum_required(VERSION 3.16)
project(SkyFlight LANGUAGES CXX)

set(CMAKE_CXX_STANDARD 17)
set(CMAKE_CXX_STANDARD_REQUIRED ON)
set(CMAKE_CXX_EXTENSIONS OFF)

find_package(OpenGL REQUIRED)
find_package(GLUT REQUIRED)

add_executable(SkyFlight src/main.cpp)
target_link_libraries(SkyFlight PRIVATE OpenGL::GL GLUT::GLUT)

if(MSVC)
    target_compile_options(SkyFlight PRIVATE /W4 /permissive-)
else()
    target_compile_options(SkyFlight PRIVATE -Wall -Wextra -Wpedantic)
endif()
