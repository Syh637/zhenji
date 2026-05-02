cmake_minimum_required(VERSION 3.0)

project("AllSamples")

SET(CMAKE_BUILD_TYPE "release")
SET(CMAKE_CXX_FLAGS_DEBUG "$ENV{CXXFLAGS} -O0 -Wall -g2 -ggdb -g")
SET(CMAKE_CXX_FLAGS_RELEASE "$ENV{CXXFLAGS} -O3 -Wall")

message(STATUS "cpu architecture is: ${CMAKE_HOST_SYSTEM_PROCESSOR}")
message(STATUS "CMAKE_SOURCE_DIR: ${CMAKE_SOURCE_DIR}")
message(STATUS "PROJECT_BINARY_DIR: ${PROJECT_BINARY_DIR}")

set(CHAOFENG_INCLUDE_DIR "${CMAKE_SOURCE_DIR}/../include")

if(DEFINED WIN32)
set(CHAOFENG_LIBRARY_DIR "${CMAKE_SOURCE_DIR}/../lib/win")
else()
set(CMAKE_CXX_FLAGS "${CMAKE_CXX_FLAGS} -std=c++11  -pthread" )
if(CMAKE_HOST_SYSTEM_PROCESSOR MATCHES "aarch64")
	set(CHAOFENG_LIBRARY_DIR "${CMAKE_SOURCE_DIR}/../lib/linux_arm64")
else()
	set(CHAOFENG_LIBRARY_DIR "${CMAKE_SOURCE_DIR}/../lib/linux_x86_64")
endif()

endif()

set(LIBRARY_OUTPUT_PATH ${PROJECT_BINARY_DIR})

set(EXECUTABLE_OUTPUT_PATH ${PROJECT_BINARY_DIR}/bin)

add_subdirectory(Capture)
add_subdirectory(CaptureAsyncTrigger)
add_subdirectory(CaptureGPIOTrigger)
add_subdirectory(HighQualityCapture)
add_subdirectory(MultipleOpenCamera)
add_subdirectory(MultipleCameras)
add_subdirectory(ValueSettings)
add_subdirectory(Version)
add_subdirectory(CalibrationParams)
