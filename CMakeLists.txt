# Ensure we use modern CMake features
cmake_minimum_required(VERSION 3.12)

PROJECT(cameraLensCalibration C CXX)

if (CMAKE_CXX_COMPILER_ID STREQUAL "GNU")
  set (CMAKE_CXX_FLAGS "--std=gnu++11 ${CMAKE_CXX_FLAGS}")
endif ()

FIND_PACKAGE(PNG REQUIRED)

# Help find Homebrew's libjpeg-turbo on macOS (keg-only)
if(APPLE)
  execute_process(COMMAND brew --prefix jpeg-turbo OUTPUT_VARIABLE LIBJPEG_PREFIX OUTPUT_STRIP_TRAILING_WHITESPACE)
  if(LIBJPEG_PREFIX)
    set(JPEG_INCLUDE_DIR "${LIBJPEG_PREFIX}/include")
    set(JPEG_LIBRARY "${LIBJPEG_PREFIX}/lib/libjpeg.dylib")
  endif()
endif()
FIND_PACKAGE(JPEG REQUIRED)

file(
        GLOB_RECURSE
        files_header
        src/*.h
)
file(
        GLOB_RECURSE
        files_cpp
        src/*.cpp
)

add_executable(cameraLensCalibration ${files_header} ${files_cpp})

# Help find Homebrew's libomp on macOS
if(APPLE)
  execute_process(COMMAND brew --prefix libomp OUTPUT_VARIABLE LIBOMP_PREFIX OUTPUT_STRIP_TRAILING_WHITESPACE)
  if(LIBOMP_PREFIX)
    set(OpenMP_C_FLAGS "-Xpreprocessor -fopenmp -I${LIBOMP_PREFIX}/include")
    set(OpenMP_CXX_FLAGS "-Xpreprocessor -fopenmp -I${LIBOMP_PREFIX}/include")
    set(OpenMP_C_LIB_NAMES "omp")
    set(OpenMP_CXX_LIB_NAMES "omp")
    set(OpenMP_omp_LIBRARY "${LIBOMP_PREFIX}/lib/libomp.dylib")
  endif()
endif()

find_package(OpenMP)
if(OpenMP_CXX_FOUND)
  target_link_libraries(cameraLensCalibration
    ${PNG_LIBRARIES} ${JPEG_LIBRARIES} OpenMP::OpenMP_CXX
  )
  if(CMAKE_CXX_COMPILER_ID STREQUAL "GNU")
    set(CMAKE_CXX_FLAGS "${CMAKE_CXX_FLAGS} -fopenmp")
  endif()
else()
  target_link_libraries(cameraLensCalibration
    ${PNG_LIBRARIES} ${JPEG_LIBRARIES}
  )
endif()

target_include_directories(cameraLensCalibration PUBLIC
  ${PNG_INCLUDE_DIRS} ${JPEG_INCLUDE_DIRS}
)

add_subdirectory(extern/pybind11)

# Create the pybind11 module
pybind11_add_module(lens_distortion_pybind python/lens_distortion_pybind.cpp ${files_header} ${files_cpp})

# Link against libpng and OpenMP
target_link_libraries(lens_distortion_pybind PRIVATE ${PNG_LIBRARIES} ${JPEG_LIBRARIES})
if(OpenMP_CXX_FOUND)
  target_link_libraries(lens_distortion_pybind PRIVATE OpenMP::OpenMP_CXX)
endif()

# Include the libpng headers
target_include_directories(lens_distortion_pybind PRIVATE ${PNG_INCLUDE_DIRS} ${JPEG_INCLUDE_DIRS})

target_compile_definitions(lens_distortion_pybind
                           PRIVATE VERSION_INFO=0.0.1)
