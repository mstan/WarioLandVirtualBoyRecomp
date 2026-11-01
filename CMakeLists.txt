cmake_minimum_required(VERSION 3.20)
project(WarioLandVirtualBoyRecomp VERSION 0.1.4 LANGUAGES C CXX)
include(CTest)
set(VBRECOMP_ROOT "${CMAKE_CURRENT_SOURCE_DIR}/vbrecomp" CACHE PATH "vbrecomp checkout")
set(RECOMP_UI_ROOT "${CMAKE_CURRENT_SOURCE_DIR}/recomp-ui" CACHE PATH "recomp-ui checkout")
option(WARIO_LAND_UI "Build the shared launcher and settings" ON)
if(NOT EXISTS "${VBRECOMP_ROOT}/CMakeLists.txt")
    message(FATAL_ERROR "Initialize dependencies with git submodule update --init --recursive, or set VBRECOMP_ROOT.")
endif()
set(VBRECOMP_GAME wario_land CACHE STRING "Generated cartridge module" FORCE)
if(WARIO_LAND_UI)
    if(NOT EXISTS "${RECOMP_UI_ROOT}/recomp_ui.cmake")
        message(FATAL_ERROR "Initialize recomp-ui with git submodule update --init --recursive, or set RECOMP_UI_ROOT.")
    endif()
    set(RECOMP_UI_ENABLE_MODS ON CACHE BOOL "Mod catalog" FORCE)
    include("${RECOMP_UI_ROOT}/recomp_ui.cmake")
endif()
add_subdirectory("${VBRECOMP_ROOT}" vbrecomp)
target_compile_definitions(vb-runtime PRIVATE
    VB_GAME_DEFAULT_INTERNAL_SCALE=4
    VB_BRANCH_OVERRIDES=1
    VB_GAME_ID="wario-land"
    VB_GAME_TITLE="Virtual Boy Wario Land Recompiled"
    VB_GAME_SHA256="abfb74c94c07808d368139db2e875cd91608f95e4ab892ac9b9d0442214c7198"
    VB_GAME_CRC32=0x133E9372u)
set_target_properties(vb-runtime PROPERTIES OUTPUT_NAME WarioLandVirtualBoyRecomp)
target_sources(vb-runtime PRIVATE src/color_mod.cpp src/widescreen_mod.cpp)
vb_state_add_identity(vb-runtime src/color_mod.cpp src/widescreen_mod.cpp
    src/material_colors.h src/streamed_cells.h)
if(BUILD_TESTING)
    add_executable(wario-material-colors-test tests/material_colors_test.cpp)
    target_include_directories(wario-material-colors-test PRIVATE src "${VBRECOMP_ROOT}/runtime/include")
    target_compile_features(wario-material-colors-test PRIVATE cxx_std_17)
    if(MSVC)
        target_compile_options(wario-material-colors-test PRIVATE /UNDEBUG)
    else()
        target_compile_options(wario-material-colors-test PRIVATE -UNDEBUG)
    endif()
    add_test(NAME wario-material-colors COMMAND wario-material-colors-test)
    add_executable(wario-streamed-cells-test tests/streamed_cells_test.cpp)
    target_include_directories(wario-streamed-cells-test PRIVATE src)
    target_compile_features(wario-streamed-cells-test PRIVATE cxx_std_17)
    if(MSVC)
        target_compile_options(wario-streamed-cells-test PRIVATE /UNDEBUG)
    else()
        target_compile_options(wario-streamed-cells-test PRIVATE -UNDEBUG)
    endif()
    add_test(NAME wario-streamed-cells COMMAND wario-streamed-cells-test)
endif()
find_package(Python3 COMPONENTS Interpreter REQUIRED)
add_custom_target(wario-land-mods ALL
    COMMAND "${Python3_EXECUTABLE}" "${CMAKE_CURRENT_SOURCE_DIR}/tools/build_mods.py"
        --out "${CMAKE_CURRENT_BINARY_DIR}/mod-packages" --runtime "$<TARGET_FILE_DIR:vb-runtime>"
    VERBATIM)
if(WARIO_LAND_UI)
    add_custom_target(wario-land-assets
        COMMAND ${CMAKE_COMMAND} -E make_directory "$<TARGET_FILE_DIR:vb-runtime>/assets/img"
        COMMAND ${CMAKE_COMMAND} -E copy_if_different
            "${CMAKE_CURRENT_SOURCE_DIR}/assets/boxart.tga"
            "$<TARGET_FILE_DIR:vb-runtime>/assets/img/boxart.tga"
        COMMAND ${CMAKE_COMMAND} -E copy_if_different
            "${CMAKE_CURRENT_SOURCE_DIR}/assets/NOTICE.md"
            "$<TARGET_FILE_DIR:vb-runtime>/assets/GAME-ART-NOTICE.md"
        VERBATIM)
    add_dependencies(vb-runtime wario-land-assets)
endif()
