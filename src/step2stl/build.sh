#!/bin/bash
# Compila o step2stl.exe (Windows, 64 bits, estatico: um .exe so, sem DLLs) a partir do Linux.
# Precisa: apt install mingw-w64 cmake ninja-build git
# Uso: src/step2stl/build.sh <pasta de trabalho>   (a compilacao do OpenCascade demora bastante na primeira vez)
# Saida: ferramentas/step2stl-1.exe na raiz do repositorio (o app baixa esse nome; mudou o conversor -> mude o numero aqui e em GerarStl.Conversor)
set -e
AQUI="$(cd "$(dirname "$0")" && pwd)"; RAIZ="$(cd "$AQUI/../.." && pwd)"
W="${1:?pasta de trabalho}"; mkdir -p "$W"; W="$(cd "$W" && pwd)"
SAIDA="$RAIZ/ferramentas/step2stl-1.exe"

if [ ! -d "$W/occt-src" ]; then git clone --depth 1 --branch V7_8_1 https://github.com/Open-Cascade-SAS/OCCT.git "$W/occt-src"; fi
cat > "$W/mingw.cmake" <<'EOF'
set(CMAKE_SYSTEM_NAME Windows)
set(CMAKE_C_COMPILER x86_64-w64-mingw32-gcc-posix)
set(CMAKE_CXX_COMPILER x86_64-w64-mingw32-g++-posix)
set(CMAKE_RC_COMPILER x86_64-w64-mingw32-windres)
set(CMAKE_FIND_ROOT_PATH /usr/x86_64-w64-mingw32)
set(CMAKE_FIND_ROOT_PATH_MODE_PROGRAM NEVER)
set(CMAKE_FIND_ROOT_PATH_MODE_LIBRARY ONLY)
set(CMAKE_FIND_ROOT_PATH_MODE_INCLUDE ONLY)
EOF
TK="TKDESTEP TKDESTL TKDE TKXCAF TKVCAF TKV3d TKService TKHLR TKCAF TKCDF TKLCAF TKXSBase TKMesh TKBool TKBO TKPrim TKShHealing TKTopAlgo TKGeomAlgo TKBRep TKGeomBase TKG3d TKG2d TKMath TKernel"
if [ ! -f "$W/occt-win/build.ninja" ]; then
  cmake -S "$W/occt-src" -B "$W/occt-win" -G Ninja -DCMAKE_TOOLCHAIN_FILE="$W/mingw.cmake" -DCMAKE_BUILD_TYPE=Release \
    -DBUILD_LIBRARY_TYPE=Static -DCMAKE_CXX_FLAGS="-Os" -DBUILD_ADDITIONAL_TOOLKITS="" \
    -DBUILD_MODULE_FoundationClasses=ON -DBUILD_MODULE_ModelingData=ON -DBUILD_MODULE_ModelingAlgorithms=ON \
    -DBUILD_MODULE_DataExchange=ON -DBUILD_MODULE_ApplicationFramework=ON -DBUILD_MODULE_Visualization=ON \
    -DBUILD_MODULE_Draw=OFF -DBUILD_MODULE_DETools=OFF -DBUILD_DOC_Overview=OFF \
    -DUSE_FREETYPE=OFF -DUSE_FREEIMAGE=OFF -DUSE_TBB=OFF -DUSE_VTK=OFF -DUSE_RAPIDJSON=OFF -DUSE_DRACO=OFF -DUSE_TCL=OFF -DUSE_XLIB=OFF -DUSE_OPENGL=OFF -DUSE_GLES2=OFF -DUSE_D3D=OFF -DUSE_FFMPEG=OFF -DUSE_OPENVR=OFF
fi
ninja -C "$W/occt-win" $TK
LIBS=""; for t in $TK; do LIBS="$LIBS -l$t"; done
mkdir -p "$(dirname "$SAIDA")"
x86_64-w64-mingw32-g++-posix -Os -s -static -std=gnu++17 -DUNICODE -D_UNICODE -D_WIN32_WINNT=0x0601 \
  -I"$W/occt-win/inc" "$AQUI/step2stl.cpp" -o "$SAIDA" \
  -L"$W/occt-win/win64/gcc/lib" -Wl,--start-group $LIBS -Wl,--end-group \
  -lws2_32 -lwsock32 -lpsapi -ladvapi32 -lgdi32 -luser32 -lshell32 -lwinmm -lopengl32
echo "pronto: $SAIDA ($(du -h "$SAIDA" | cut -f1))"
