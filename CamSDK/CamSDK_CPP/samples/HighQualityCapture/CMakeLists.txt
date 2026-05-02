cmake_minimum_required(VERSION 3.0)

project("AllSamples")

set(LINKER_LIBS "")

INCLUDE_DIRECTORIES(
	  ${CHAOFENG_INCLUDE_DIR}
	  ${CHAOFENG_INCLUDE_DIR}/3rdparty
)

LINK_DIRECTORIES(
				${CHAOFENG_LIBRARY_DIR}
				${CHAOFENG_LIBRARY_DIR}/3rdparty/opencv
)
list(APPEND LINKER_LIBS PUBLIC
				CameraPro
				opencv_core
				opencv_imgcodecs
				opencv_imgproc
)
list(APPEND CURRENT_SOURCES
	${CMAKE_CURRENT_SOURCE_DIR}/main.cpp
	)

source_group("Source" FILES ${CURRENT_SOURCES})

add_executable(HighQualityCapture${CURRENT_HEADERS} ${CURRENT_SOURCES} )

target_link_libraries(HighQualityCapture PUBLIC ${LINKER_LIBS})

