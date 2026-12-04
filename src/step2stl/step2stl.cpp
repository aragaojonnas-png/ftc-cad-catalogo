// step2stl: converte um STEP (ou so uma parte dele) em STL. Usado pelo FTC_CAD quando a pessoa pede o STL de uma parte.
// Uso: step2stl <entrada.step> <#rotulo do PRODUCT_DEFINITION da parte, ou "-" para o arquivo todo> <saida.stl>
// Le a parte direto do STEP grande (sem criar um STEP intermediario). Saida em milimetros, STL binario.
// Codigo de saida: 0 ok, 2 nao leu o STEP, 3 nao achou a parte, 4 parte sem geometria, 5 nao gravou o STL.
#include <STEPControl_Reader.hxx>
#include <XSControl_WorkSession.hxx>
#include <Interface_InterfaceModel.hxx>
#include <Interface_Static.hxx>
#include <TopoDS_Shape.hxx>
#include <BRepMesh_IncrementalMesh.hxx>
#include <BRepBndLib.hxx>
#include <Bnd_Box.hxx>
#include <StlAPI_Writer.hxx>
#include <Message.hxx>
#include <Message_Messenger.hxx>
#include <cstdio>
#include <cstring>
#include <cmath>
#include <string>
#include <vector>
#ifdef _WIN32
#include <windows.h>
#include <shellapi.h>
#endif

int main(int argc, char** argv0)
{
  // caminhos com acento (Peças, Eletrônica...): no Windows le a linha de comando em Unicode e passa UTF-8, que e o que o OpenCascade espera
  std::vector<std::string> args(argv0, argv0 + argc);
#ifdef _WIN32
  int nw = 0; LPWSTR* w = CommandLineToArgvW(GetCommandLineW(), &nw);
  if (w != NULL)
  {
    args.clear();
    for (int i = 0; i < nw; i++)
    {
      int n = WideCharToMultiByte(CP_UTF8, 0, w[i], -1, NULL, 0, NULL, NULL);
      std::string u(n > 0 ? n - 1 : 0, '\0');
      if (n > 1) WideCharToMultiByte(CP_UTF8, 0, w[i], -1, &u[0], n, NULL, NULL);
      args.push_back(u);
    }
    LocalFree(w); argc = nw;
  }
#endif
  std::vector<char*> argv; for (size_t i = 0; i < args.size(); i++) argv.push_back(&args[i][0]);
  if (argc != 4) { std::fprintf(stderr, "uso: step2stl entrada.step (#rotulo|-) saida.stl\n"); return 1; }
  Message::DefaultMessenger()->RemovePrinters(STANDARD_TYPE(Message_Printer));   // sem mensagens do OCCT no console
  Interface_Static::SetCVal("xstep.cascade.unit", "MM");
  STEPControl_Reader leitor;
  if (leitor.ReadFile(argv[1]) != IFSelect_RetDone) return 2;
  if (std::strcmp(argv[2], "-") == 0) leitor.TransferRoots();
  else
  {
    Standard_Integer n = leitor.WS()->Model()->NextNumberForLabel(argv[2], 0, Standard_True);
    if (n <= 0) return 3;
    leitor.TransferOne(n);
  }
  TopoDS_Shape forma = leitor.OneShape();
  if (forma.IsNull()) return 4;
  Bnd_Box caixa; BRepBndLib::Add(forma, caixa);
  if (caixa.IsVoid()) return 4;
  double diag = std::sqrt(caixa.SquareExtent());
  double desvio = diag * 0.0005; if (desvio < 0.005) desvio = 0.005;      // detalhe proporcional ao tamanho da peca
  BRepMesh_IncrementalMesh malha(forma, desvio, Standard_False, 0.3, Standard_True);
  StlAPI_Writer escritor; escritor.ASCIIMode() = Standard_False;
  return escritor.Write(forma, argv[3]) ? 0 : 5;
}
