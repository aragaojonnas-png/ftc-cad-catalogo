#!/bin/sh
# Compila o aplicativo (precisa do Mono: apt install mono-mcs) e copia FTC_CAD.exe para a raiz do repositorio.
# Compila contra as referencias oficiais do .NET Framework 4.5 (pacote NuGet da Microsoft, baixado uma vez para ~/.cache):
# assim so entram funcoes que existem no Windows. Compilar contra o mscorlib do Mono deixava passar funcoes que o
# .NET Framework nao tem (ex.: string.TrimStart(char)), e o app dava MissingMethodException no Windows.
# Depois de compilar: aumente a versao em versao.txt (senao os PCs nao baixam o .exe novo) e faca commit + push.
set -e
cd "$(dirname "$0")"
REF="${HOME}/.cache/ftccad-ref45"
R="$REF/build/.NETFramework/v4.5"
if [ ! -f "$R/mscorlib.dll" ]; then
  mkdir -p "$REF"
  curl -sSL -o "$REF/ref.zip" "https://www.nuget.org/api/v2/package/Microsoft.NETFramework.ReferenceAssemblies.net45/1.0.3"
  (cd "$REF" && unzip -qo ref.zip)
fi
mcs -nostdlib -noconfig -target:winexe -out:FTC_CAD.exe -win32icon:src/ftc.ico \
  -r:"$R/mscorlib.dll" -r:"$R/System.dll" -r:"$R/System.Core.dll" -r:"$R/System.Xml.dll" \
  -r:"$R/System.Windows.Forms.dll" -r:"$R/System.Drawing.dll" -r:"$R/System.Web.Extensions.dll" \
  -r:"$R/System.IO.Compression.dll" -r:"$R/System.IO.Compression.FileSystem.dll" -r:"$R/Microsoft.VisualBasic.dll" src/FtcCad.cs
echo "FTC_CAD.exe compilado. Lembre de atualizar versao.txt."
