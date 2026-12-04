// FTC_CAD - aplicativo do catalogo de pecas STEP (goBILDA, REV, AndyMark).
// Um unico .exe: abre o catalogo, atualiza sozinho, baixa pecas sob demanda e cuida das pecas da equipe.
// Janelas nativas do Windows (sem terminal, sem PowerShell).
using System;
using System.Collections;
using System.Collections.Generic;
using System.Diagnostics;
using System.Drawing;
using System.IO;
using System.IO.Compression;
using System.Net;
using System.Reflection;
using System.Runtime.InteropServices;
using System.Text;
using System.Text.RegularExpressions;
using System.Threading;
using System.Threading.Tasks;
using System.Web.Script.Serialization;
using System.Windows.Forms;
using Microsoft.Win32;

namespace FtcCad
{
    // ------------------------------------------------------------------ tema
    static class Tema
    {
        public static readonly Color Fundo = Color.FromArgb(19, 14, 34);
        public static readonly Color Campo = Color.FromArgb(30, 22, 55);
        public static readonly Color Texto = Color.FromArgb(236, 230, 250);
        public static readonly Color Suave = Color.FromArgb(170, 160, 200);
        public static readonly Color Titulo = Color.FromArgb(182, 146, 246);
        public static readonly Color Botao = Color.FromArgb(124, 58, 237);
        public static readonly Color BotaoCinza = Color.FromArgb(60, 48, 92);

        public static Form Janela(string titulo, int w, int h)
        {
            Form f = new Form();
            f.AutoScaleDimensions = new SizeF(96F, 96F);
            f.AutoScaleMode = AutoScaleMode.Dpi;
            f.Text = titulo;
            f.ClientSize = new Size(w, h);
            f.StartPosition = FormStartPosition.CenterScreen;
            f.FormBorderStyle = FormBorderStyle.FixedDialog;
            f.MaximizeBox = false; f.MinimizeBox = true;
            f.BackColor = Fundo; f.ForeColor = Texto;
            f.Font = new Font("Segoe UI", 9.75F);
            try { f.Icon = Icon.ExtractAssociatedIcon(Program.Exe); } catch { }
            return f;
        }
        public static Label Rotulo(Control pai, string txt, int x, int y, int w, int h)
        {
            Label l = new Label(); l.Text = txt; l.SetBounds(x, y, w, h); l.AutoEllipsis = true; pai.Controls.Add(l); return l;
        }
        public static TextBox Caixa(Control pai, int x, int y, int w)
        {
            TextBox t = new TextBox(); t.SetBounds(x, y, w, 26); t.BackColor = Campo; t.ForeColor = Texto;
            t.BorderStyle = BorderStyle.FixedSingle; pai.Controls.Add(t); return t;
        }
        public static ComboBox Combo(Control pai, int x, int y, int w, bool livre)
        {
            ComboBox c = new ComboBox(); c.SetBounds(x, y, w, 26);
            c.DropDownStyle = livre ? ComboBoxStyle.DropDown : ComboBoxStyle.DropDownList;
            c.BackColor = Campo; c.ForeColor = Texto; c.FlatStyle = FlatStyle.Flat; pai.Controls.Add(c); return c;
        }
        public static ListBox Lista(Control pai, int x, int y, int w, int h)
        {
            ListBox l = new ListBox(); l.SetBounds(x, y, w, h); l.BackColor = Campo; l.ForeColor = Texto; l.BorderStyle = BorderStyle.FixedSingle;
            l.SelectionMode = SelectionMode.MultiExtended; l.HorizontalScrollbar = true; pai.Controls.Add(l); return l;
        }
        public static CheckBox Marca(Control pai, string txt, int x, int y, int w)
        {
            CheckBox c = new CheckBox(); c.Text = txt; c.SetBounds(x, y, w, 22); c.ForeColor = Texto; pai.Controls.Add(c); return c;
        }
        public static Button Botao_(Control pai, string txt, int x, int y, int w, int h, bool cinza)
        {
            Button b = new Button(); b.Text = txt; b.SetBounds(x, y, w, h); b.FlatStyle = FlatStyle.Flat;
            b.BackColor = cinza ? BotaoCinza : Botao; b.ForeColor = Color.White; b.FlatAppearance.BorderSize = 0;
            b.UseVisualStyleBackColor = false; pai.Controls.Add(b); return b;
        }
        public static DialogResult Msg(string texto, string titulo, MessageBoxButtons b, MessageBoxIcon i)
        {
            return MessageBox.Show(texto, titulo, b, i);
        }
    }

    // ------------------------------------------------------------------ configuracao / json
    static class Json
    {
        public static JavaScriptSerializer S()
        {
            JavaScriptSerializer s = new JavaScriptSerializer(); s.MaxJsonLength = int.MaxValue; s.RecursionLimit = 100; return s;
        }
        public static Dictionary<string, object> LerObj(string path)
        {
            try { return S().Deserialize<Dictionary<string, object>>(File.ReadAllText(path, Encoding.UTF8)); }
            catch { return new Dictionary<string, object>(); }
        }
        public static string Str(Dictionary<string, object> d, string k)
        {
            object v; if (d != null && d.TryGetValue(k, out v) && v != null) return Convert.ToString(v); return "";
        }
    }

    static class Cfg
    {
        static string Caminho { get { return Path.Combine(Program.Root, "config.json"); } }
        public static Dictionary<string, object> Ler() { return File.Exists(Caminho) ? Json.LerObj(Caminho) : new Dictionary<string, object>(); }
        public static string Get(string k) { return Json.Str(Ler(), k); }
        public static void Set(string k, string v)
        {
            Dictionary<string, object> d = Ler(); d[k] = v;
            File.WriteAllText(Caminho, Json.S().Serialize(d), new UTF8Encoding(true));
        }
        public static string PastaEquipe()
        {
            string p = Get("pastaEquipe"); return (p != "" && Directory.Exists(p)) ? p : null;
        }
        // pergunta a pasta compartilhada da equipe (Google Drive) e guarda; devolve null se cancelar
        public static string PedirPastaEquipe(string titulo)
        {
            string p = EscolherPasta(titulo, "");
            if (p != null) Set("pastaEquipe", p);
            return p;
        }
        // so pergunta (nao grava); inicial = onde a janela abre ("" = padrao do Windows)
        public static string EscolherPasta(string titulo, string inicial)
        {
            Tema.Msg("Escolha a pasta compartilhada da equipe.\r\n\r\nEla precisa ser uma pasta do seu computador que o Google Drive para computador sincroniza (por exemplo dentro de 'Meu Drive' ou 'Drives compartilhados'). Todos da equipe escolhem a mesma pasta do Drive.", titulo, MessageBoxButtons.OK, MessageBoxIcon.Information);
            using (FolderBrowserDialog fb = new FolderBrowserDialog())
            {
                fb.Description = "Pasta compartilhada da equipe (sincronizada pelo Google Drive)";
                if (inicial != "" && Directory.Exists(inicial)) fb.SelectedPath = inicial;
                if (fb.ShowDialog() != DialogResult.OK) return null;
                return fb.SelectedPath;
            }
        }
    }

    // ------------------------------------------------------------------ lista de pecas (manifesto.json)
    class Item { public string D; public string U; public string[] C; public long S; }

    static class Manifesto
    {
        public static List<Item> Ler()
        {
            List<Item> r = new List<Item>();
            string p = Path.Combine(Program.Root, "manifesto.json");
            if (!File.Exists(p)) return r;
            object o = Json.S().DeserializeObject(File.ReadAllText(p, Encoding.UTF8));
            foreach (object x in (IEnumerable)o)
            {
                Dictionary<string, object> d = (Dictionary<string, object>)x;
                Item it = new Item();
                it.D = Json.Str(d, "d"); it.U = Json.Str(d, "u"); it.S = d.ContainsKey("s") && d["s"] != null ? Convert.ToInt64(d["s"]) : 0;
                List<string> c = new List<string>();
                object co; if (d.TryGetValue("c", out co) && co is IEnumerable && !(co is string)) foreach (object e in (IEnumerable)co) c.Add(Convert.ToString(e));
                it.C = c.ToArray();
                r.Add(it);
            }
            return r;
        }
        static string Chave(string s) { return Regex.Replace(s.ToLowerInvariant(), @"\.(step|stp)$", ""); }
        public static Item Achar(string chave)
        {
            string k = Chave(chave.Replace('\\', '/'));
            foreach (Item it in Ler()) if (Chave(it.D) == k) return it;
            return null;
        }
        public static string Destino(Item it) { return Path.Combine(Program.Root, it.D.Replace('/', '\\')); }
        public static bool Tudo_Pular(Item it) { return it.D.StartsWith("REV/ION") || it.D.Contains("Robotics Competition") || it.D.Contains(" (FRC)/"); }
    }

    // ------------------------------------------------------------------ download e extracao
    static class Rede
    {
        // user-agent completo: o site da WCP recusa (406) quem se apresenta so como "Mozilla/5.0"
        public const string Agente = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36";
        public static void Preparar()
        {
            try { ServicePointManager.SecurityProtocol = (SecurityProtocolType)3072; } catch { }
            ServicePointManager.DefaultConnectionLimit = 32;
        }
        // devolve false se foi cancelado. aoProgresso(lidos,total) devolve true para cancelar.
        public static bool Baixar(string url, string tmp, Func<long, long, bool> aoProgresso)
        {
            HttpWebRequest rq = (HttpWebRequest)WebRequest.Create(url);
            rq.UserAgent = Rede.Agente; rq.Timeout = 30000; rq.ReadWriteTimeout = 30000;
            using (WebResponse rs = rq.GetResponse())
            using (Stream ent = rs.GetResponseStream())
            using (FileStream sai = File.Create(tmp))
            {
                long total = rs.ContentLength, lido = 0; byte[] buf = new byte[65536]; int n;
                while ((n = ent.Read(buf, 0, buf.Length)) > 0)
                {
                    sai.Write(buf, 0, n); lido += n;
                    if (aoProgresso != null && aoProgresso(lido, total)) return false;
                }
            }
            return true;
        }
        public static string Texto(string nome, int timeoutMs)
        {
            HttpWebRequest rq = (HttpWebRequest)WebRequest.Create(Program.Base + nome + "?t=" + Guid.NewGuid().ToString("N"));
            rq.UserAgent = Rede.Agente; rq.Timeout = timeoutMs; rq.ReadWriteTimeout = timeoutMs;
            using (WebResponse rs = rq.GetResponse())
            using (StreamReader sr = new StreamReader(rs.GetResponseStream(), Encoding.UTF8)) return sr.ReadToEnd();
        }
        // commit atual de um branch (API do GitHub, sem login: 60 pedidos por hora, sobra)
        public static string Sha(string ramo, int timeoutMs)
        {
            HttpWebRequest rq = (HttpWebRequest)WebRequest.Create("https://api.github.com/repos/aragaojonnas-png/ftc-cad-catalogo/commits/" + ramo);
            rq.UserAgent = Rede.Agente; rq.Accept = "application/vnd.github.sha"; rq.Timeout = timeoutMs; rq.ReadWriteTimeout = timeoutMs;
            using (WebResponse rs = rq.GetResponse())
            using (StreamReader sr = new StreamReader(rs.GetResponseStream(), Encoding.ASCII))
            {
                string v = sr.ReadToEnd().Trim();
                if (!Regex.IsMatch(v, "^[0-9a-f]{40}$")) throw new Exception("resposta inesperada do GitHub");
                return v;
            }
        }
        public static void Arquivo(string nome, string destino)
        {
            string tmp = destino + ".novo";
            Baixar(Program.Base + nome + "?t=" + Guid.NewGuid().ToString("N"), tmp, null);
            if (new FileInfo(tmp).Length < 100) { File.Delete(tmp); throw new Exception("arquivo inválido: " + nome); }
            if (File.Exists(destino)) File.Delete(destino);
            File.Move(tmp, destino);
        }
    }

    static class Pecas
    {
        // tira a peca do arquivo baixado (zip, inclusive zip dentro de zip) e confere o cabecalho STEP
        public static void Instalar(Item it, string tmp)
        {
            string final = Manifesto.Destino(it);
            string dir = Path.GetDirectoryName(final);
            if (!Directory.Exists(dir)) Directory.CreateDirectory(dir);
            string parcial = final + ".part";
            try
            {
                if (it.C.Length == 0) File.Copy(tmp, parcial, true);
                else
                {
                    using (FileStream fs = File.OpenRead(tmp))
                    {
                        ZipArchive zip = new ZipArchive(fs, ZipArchiveMode.Read);
                        for (int i = 0; i < it.C.Length; i++)
                        {
                            string nome = it.C[i].Replace('\\', '/');
                            ZipArchiveEntry e = null;
                            foreach (ZipArchiveEntry z in zip.Entries) if (z.FullName.Replace('\\', '/') == nome) { e = z; break; }
                            if (e == null) throw new Exception("entrada não achada no zip: " + nome);
                            if (i < it.C.Length - 1)
                            {
                                MemoryStream ms = new MemoryStream();
                                using (Stream es = e.Open()) es.CopyTo(ms);
                                ms.Position = 0; zip = new ZipArchive(ms, ZipArchiveMode.Read);
                            }
                            else using (Stream es = e.Open()) using (FileStream o = File.Create(parcial)) es.CopyTo(o);
                        }
                    }
                }
                byte[] b = new byte[40]; int n;
                using (FileStream f2 = File.OpenRead(parcial)) n = f2.Read(b, 0, 40);
                if (!Encoding.ASCII.GetString(b, 0, n).Contains("ISO-10303")) throw new Exception("o arquivo baixado não é um STEP");
                if (File.Exists(final)) File.Delete(final);
                File.Move(parcial, final);
            }
            finally { if (File.Exists(parcial)) { try { File.Delete(parcial); } catch { } } }
        }
    }

    // ------------------------------------------------------------------ catalogo: listas lidas pelo catalogo.html
    static class Listas
    {
        public static int Baixadas()
        {
            string raiz = Program.Root.TrimEnd('\\', '/');
            List<string> l = new List<string>();
            try
            {
                foreach (string f in Directory.EnumerateFiles(raiz, "*.*", SearchOption.AllDirectories))
                {
                    string ext = Path.GetExtension(f).ToLowerInvariant();
                    if (ext != ".step" && ext != ".stp") continue;
                    string rel = f.Substring(raiz.Length + 1).Replace('\\', '/');
                    if (rel.StartsWith("_KITS", StringComparison.OrdinalIgnoreCase)) continue;
                    l.Add(Regex.Replace(rel, @"\.(step|stp)$", "", RegexOptions.IgnoreCase).ToLowerInvariant());
                }
            }
            catch { }
            File.WriteAllText(Path.Combine(raiz, "baixadas.js"), "window.BAIXADAS = " + Json.S().Serialize(l) + ";", new UTF8Encoding(false));
            return l.Count;
        }

        public static int Extras()
        {
            string saida = Path.Combine(Program.Root, "extras.js");
            string pasta = Cfg.PastaEquipe();
            List<Dictionary<string, object>> l = new List<Dictionary<string, object>>();
            List<object> erros = new List<object>();        // pecas que nao deu para ler: o catalogo mostra o motivo (antes sumiam sem aviso)
            Action<string, string> erro = delegate(string onde, string msg) { Dictionary<string, object> d = new Dictionary<string, object>(); d["n"] = onde; d["e"] = msg; erros.Add(d); };
            string cfg = Cfg.Get("pastaEquipe");
            if (pasta == null && cfg != "") erro(cfg, "a pasta da equipe não foi encontrada (o Google Drive está aberto?)");
            if (pasta != null)
            {
                string baseDir = Path.Combine(pasta, "Pecas");
                if (Directory.Exists(baseDir))
                {
                    List<string> origens = new List<string>();
                    try
                    {
                        foreach (string j in Directory.GetFiles(baseDir, "*.json", SearchOption.AllDirectories))
                        {
                            if (string.Equals(Path.GetFileName(j), PecaEquipe.NomeJson, StringComparison.OrdinalIgnoreCase)) origens.Add(j);          // formato novo: pasta com peca.json
                            else if (File.Exists(j.Substring(0, j.Length - 5))) origens.Add(j.Substring(0, j.Length - 5));                                // formato antigo: x.step + x.step.json
                        }
                    }
                    catch (Exception ex) { erro(baseDir, "não consegui listar a pasta: " + ex.Message); }
                    foreach (string o in origens)
                    {
                        string nome = string.Equals(Path.GetFileName(o), PecaEquipe.NomeJson, StringComparison.OrdinalIgnoreCase) ? Path.GetFileName(Path.GetDirectoryName(o)) : Path.GetFileNameWithoutExtension(o);      // formato antigo: o nome do .step
                        try
                        {
                            Dictionary<string, object> e = PecaEquipe.Linha(pasta, o);
                            if (e != null) l.Add(e); else erro(nome, "a pasta da peça ainda não tem arquivos (o Google Drive pode estar sincronizando)");
                        }
                        catch (Exception ex) { erro(nome, ex.GetType().Name + ": " + ex.Message); }
                    }
                }
            }
            File.WriteAllText(saida, "window.EXTRAS = " + Json.S().Serialize(l) + ";\r\nwindow.EXTRAS_ERROS = " + Json.S().Serialize(erros) + ";\r\nwindow.EXTRAS_PASTA = " + Json.S().Serialize(cfg) + ";", new UTF8Encoding(false));
            return l.Count;
        }

        // estoque.js: pecas que a equipe marcou como disponiveis (estoque.json fica na pasta compartilhada)
        public static void Estoque()
        {
            string saida = Path.Combine(Program.Root, "estoque.js");
            string pasta = Cfg.PastaEquipe();
            Dictionary<string, object> d = new Dictionary<string, object>();
            if (pasta != null)
            {
                try { d = EstoqueEquipe.Ler(pasta); }
                catch { return; }          // arquivo ilegivel (Drive sincronizando): mantem o estoque.js anterior
            }
            File.WriteAllText(saida, "window.ESTOQUE = " + Json.S().Serialize(d) + ";", new UTF8Encoding(false));
        }

        public static List<string> Grupos(string pasta)
        {
            List<string> g = new List<string>();
            string b = Path.Combine(pasta, "Pecas");
            if (Directory.Exists(b))
                foreach (string j in Directory.GetFiles(b, "*.json", SearchOption.AllDirectories))
                {
                    // so os dados das pecas (peca.json, ou x.step.json do formato antigo): uma peca pode ter outros .json entre os arquivos dela
                    bool dados = string.Equals(Path.GetFileName(j), PecaEquipe.NomeJson, StringComparison.OrdinalIgnoreCase) || File.Exists(j.Substring(0, j.Length - 5));
                    if (!dados) continue;
                    string x;
                    try { x = Json.Str(Json.LerObj(j), "grupo").Trim(); } catch { continue; }     // um arquivo ilegivel nao apaga a lista toda
                    if (x != "" && !g.Contains(x)) g.Add(x);
                }
            g.Sort(); return g;
        }
    }

    // ------------------------------------------------------------------ integracao com o Windows (atalhos, endereco ftccad://)
    static class Sistema
    {
        public static void Atalhos(bool soExistentes)
        {
            string[] destinos = new string[] {
                Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.DesktopDirectory), "Catálogo FTC_CAD.lnk"),
                Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.Programs), "Catálogo FTC_CAD.lnk") };
            // atalhos antigos (versao com PowerShell) sao trocados pelo novo
            string[] antigos = new string[] {
                Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.DesktopDirectory), "Catalogo FTC_CAD.lnk"),
                Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.Programs), "Catalogo FTC_CAD.lnk") };
            bool teveAntigo = false;
            foreach (string a in antigos) if (File.Exists(a)) { teveAntigo = true; try { File.Delete(a); } catch { } }
            Type t = Type.GetTypeFromProgID("WScript.Shell");
            if (t == null) return;
            object sh = Activator.CreateInstance(t);
            foreach (string lnk in destinos)
            {
                if (soExistentes && !teveAntigo && !File.Exists(lnk)) continue;
                object sc = t.InvokeMember("CreateShortcut", BindingFlags.InvokeMethod, null, sh, new object[] { lnk });
                Type st = sc.GetType();
                st.InvokeMember("TargetPath", BindingFlags.SetProperty, null, sc, new object[] { Program.Exe });
                st.InvokeMember("WorkingDirectory", BindingFlags.SetProperty, null, sc, new object[] { Program.Root });
                st.InvokeMember("IconLocation", BindingFlags.SetProperty, null, sc, new object[] { Program.Exe + ",0" });
                st.InvokeMember("Description", BindingFlags.SetProperty, null, sc, new object[] { "Catálogo de peças FTC_CAD" });
                st.InvokeMember("Save", BindingFlags.InvokeMethod, null, sc, null);
            }
        }

        // so para o usuario atual (HKCU), nao precisa de administrador
        public static void Protocolo()
        {
            try
            {
                using (RegistryKey k = Registry.CurrentUser.CreateSubKey(@"Software\Classes\ftccad"))
                {
                    k.SetValue("", "URL:FTC CAD"); k.SetValue("URL Protocol", "");
                    using (RegistryKey ic = k.CreateSubKey("DefaultIcon")) ic.SetValue("", "\"" + Program.Exe + "\",0");
                    using (RegistryKey c = k.CreateSubKey(@"shell\open\command")) c.SetValue("", "\"" + Program.Exe + "\" \"%1\"");
                }
            }
            catch { }
        }

        // manda para a Lixeira com o FileSystem do Microsoft.VisualBasic (vem com o .NET Framework; certo em 32 e 64 bits).
        // Se nao der (arquivo aberto em outro programa...), lanca excecao: NUNCA apaga de vez.
        // (Antes: SHFileOperation com a estrutura no formato de 32 bits falhava sempre no Windows 64 bits e o app apagava de vez.)
        public static void ParaLixeira(string p)
        {
            try
            {
                if (Directory.Exists(p)) Microsoft.VisualBasic.FileIO.FileSystem.DeleteDirectory(p, Microsoft.VisualBasic.FileIO.UIOption.OnlyErrorDialogs, Microsoft.VisualBasic.FileIO.RecycleOption.SendToRecycleBin, Microsoft.VisualBasic.FileIO.UICancelOption.ThrowException);
                else if (File.Exists(p)) Microsoft.VisualBasic.FileIO.FileSystem.DeleteFile(p, Microsoft.VisualBasic.FileIO.UIOption.OnlyErrorDialogs, Microsoft.VisualBasic.FileIO.RecycleOption.SendToRecycleBin, Microsoft.VisualBasic.FileIO.UICancelOption.ThrowException);
            }
            catch (Exception ex)
            {
                throw new Exception("Não consegui mandar '" + Path.GetFileName(p) + "' para a Lixeira (" + ex.Message + "). Se algum arquivo dela estiver aberto em outro programa (Fusion, visualizador, Explorer), feche e tente de novo. Nada foi apagado de vez.");
            }
        }

        [DllImport("user32.dll")] public static extern bool SetProcessDPIAware();
    }

    // ------------------------------------------------------------------ janela de progresso
    class JanelaProgresso : Form
    {
        public Label LNome, LStatus, LDetalhe; public ProgressBar Barra; public Button Btn;
        public volatile bool Cancelar;
        public JanelaProgresso(string titulo, string nome, int w)
        {
            AutoScaleDimensions = new SizeF(96F, 96F); AutoScaleMode = AutoScaleMode.Dpi;
            Text = titulo; ClientSize = new Size(w, 170); StartPosition = FormStartPosition.CenterScreen;
            FormBorderStyle = FormBorderStyle.FixedDialog; MaximizeBox = false;
            BackColor = Tema.Fundo; ForeColor = Tema.Texto; Font = new Font("Segoe UI", 9.75F);
            try { Icon = Icon.ExtractAssociatedIcon(Program.Exe); } catch { }
            LNome = Tema.Rotulo(this, nome, 20, 14, w - 40, 26); LNome.Font = new Font("Segoe UI Semibold", 11.5F); LNome.ForeColor = Tema.Titulo;
            LStatus = Tema.Rotulo(this, "Conectando...", 20, 48, w - 40, 22);
            Barra = new ProgressBar(); Barra.SetBounds(20, 76, w - 40, 22); Barra.Minimum = 0; Barra.Maximum = 1000; Controls.Add(Barra);
            LDetalhe = Tema.Rotulo(this, "", 20, 104, w - 40, 22); LDetalhe.ForeColor = Tema.Suave;
            Btn = Tema.Botao_(this, "Cancelar", w - 140, 128, 120, 32, false);
            Btn.Click += delegate { if (Btn.Text == "Fechar") Close(); else { Cancelar = true; Btn.Enabled = false; LStatus.Text = "Cancelando..."; } };
            FormClosing += delegate { Cancelar = true; };
        }
        public void Ui(Action a) { try { if (IsHandleCreated && !IsDisposed) BeginInvoke(a); } catch { } }
        public void Progresso(long lido, long total)
        {
            Ui(delegate
            {
                if (total > 0) { Barra.Value = (int)Math.Min(1000, 1000 * lido / total); LStatus.Text = string.Format("Baixando... {0:0.0} de {1:0.0} MB", lido / 1048576.0, total / 1048576.0); }
                else LStatus.Text = string.Format("Baixando... {0:0.0} MB", lido / 1048576.0);
            });
        }
    }

    // ------------------------------------------------------------------ baixar UMA peca (clique no catalogo)
    static class Baixar
    {
        public static void Rodar(string arquivo)
        {
            Item it = Manifesto.Achar(arquivo);
            if (it == null) { Tema.Msg("Não encontrei essa peça na lista do catálogo.", "Baixar peça - FTC_CAD", MessageBoxButtons.OK, MessageBoxIcon.Warning); return; }
            string destino = Manifesto.Destino(it);
            string nome = Path.GetFileNameWithoutExtension(destino);
            JanelaProgresso f = new JanelaProgresso("Baixar peça - FTC_CAD", nome, 520);
            bool ok = false; string erro = null;
            f.Shown += delegate
            {
                Thread th = new Thread(delegate()
                {
                    string tmp = Path.Combine(Path.GetTempPath(), Guid.NewGuid().ToString() + ".bin");
                    try
                    {
                        if (File.Exists(destino) && new FileInfo(destino).Length > 0) ok = true;
                        else if (Rede.Baixar(it.U, tmp, delegate(long l, long t) { f.Progresso(l, t); return f.Cancelar; }))
                        {
                            f.Ui(delegate { f.Barra.Style = ProgressBarStyle.Marquee; f.LStatus.Text = "Extraindo e conferindo o arquivo..."; });
                            Pecas.Instalar(it, tmp); ok = true;
                        }
                    }
                    catch (Exception ex) { erro = ex.Message; }
                    finally { try { if (File.Exists(tmp)) File.Delete(tmp); } catch { } }
                    f.Ui(delegate
                    {
                        if (!ok) { f.Close(); return; }
                        try { Clipboard.SetText(destino); } catch { }
                        try { Listas.Baixadas(); } catch { }
                        f.Barra.Style = ProgressBarStyle.Blocks; f.Barra.Value = 1000;
                        f.LStatus.Text = "Pronto! O caminho do arquivo foi copiado."; f.LDetalhe.Text = destino;
                        f.Cancelar = false; f.Btn.Enabled = true; f.Btn.Text = "Fechar";
                        System.Windows.Forms.Timer tm = new System.Windows.Forms.Timer(); tm.Interval = 1800;
                        tm.Tick += delegate { tm.Stop(); f.Close(); }; tm.Start();
                    });
                });
                th.IsBackground = true; th.Start();
            };
            f.ShowDialog();
            if (!ok && erro != null) Tema.Msg("Não consegui baixar:\r\n\r\n" + erro + "\r\n\r\nConfira a internet e tente de novo.", "Baixar peça - FTC_CAD", MessageBoxButtons.OK, MessageBoxIcon.Error);
        }
    }

    // ------------------------------------------------------------------ peca da equipe: uma pasta com varios arquivos de qualquer tipo
    // Formato novo: Pecas\<Tipo>\<Nome>\peca.json + os arquivos da peca (a lista de arquivos e a propria pasta).
    // Formato antigo: Pecas\<Tipo>\x.step + x.step.json (peca de um arquivo so); continua funcionando e vira pasta quando for editada.
    class PecaEquipe
    {
        public const string NomeJson = "peca.json";
        // para a lixeira; os testes trocam por File.Delete
        public static Action<string> Lixeira = delegate(string p) { Sistema.ParaLixeira(p); };

        public string Pasta, BaseDir, ArqJson, Dir, Step; public bool Legado; public Dictionary<string, object> Meta;

        static string BaseDe(string pasta) { return Path.GetFullPath(Path.Combine(pasta, "Pecas")).TrimEnd('\\', '/'); }
        static bool Dentro(string baseDir, string full) { return full.StartsWith(baseDir + Path.DirectorySeparatorChar, StringComparison.OrdinalIgnoreCase); }
        static bool Igual(string a, string b) { return string.Equals(Path.GetFullPath(a).TrimEnd('\\', '/'), Path.GetFullPath(b).TrimEnd('\\', '/'), StringComparison.OrdinalIgnoreCase); }

        // origem: o peca.json, a pasta da peca, ou (formato antigo) o .step. Lanca excecao com mensagem clara se nao for uma peca da equipe.
        public static PecaEquipe Abrir(string pasta, string origem)
        {
            string baseDir = BaseDe(pasta);
            string full = Path.GetFullPath(origem).TrimEnd('\\', '/');
            if (!Dentro(baseDir, full)) throw new Exception("Esse arquivo não está na pasta da equipe.");
            PecaEquipe p = new PecaEquipe(); p.Pasta = pasta; p.BaseDir = baseDir;
            if (Directory.Exists(full)) full = Path.Combine(full, NomeJson);
            if (string.Equals(Path.GetFileName(full), NomeJson, StringComparison.OrdinalIgnoreCase))
            {
                if (!File.Exists(full)) throw new Exception("Não achei a peça (falta o peca.json).");
                p.ArqJson = full; p.Dir = Path.GetDirectoryName(full); p.Legado = false;
            }
            else
            {
                if (!File.Exists(full)) throw new Exception("Não achei esse arquivo na pasta da equipe.");
                if (!File.Exists(full + ".json")) throw new Exception("Esse arquivo não é uma peça adicionada pela equipe (não tem o .json).");
                p.ArqJson = full + ".json"; p.Step = full; p.Dir = Path.GetDirectoryName(full); p.Legado = true;
            }
            p.Meta = Json.LerObj(p.ArqJson);
            return p;
        }

        public string Nome { get { string n = Json.Str(Meta, "nome"); if (n != "") return n; return Legado ? Path.GetFileNameWithoutExtension(Step) : Path.GetFileName(Dir); } }
        public string Codigo { get { return Json.Str(Meta, "codigo"); } }
        public string Tipo { get { string t = Json.Str(Meta, "tipo"); return t != "" ? t : "Outros"; } }
        string Ref { get { return Legado ? Step : Dir; } }
        public string Chave { get { return EstoqueEquipe.Chave(Tipo, Json.Str(Meta, "nome"), Codigo, Ref); } }

        static int Posto(string f) { string e = Path.GetExtension(f).ToLowerInvariant(); return (e == ".step" || e == ".stp") ? 0 : 1; }
        static bool Ignorado(string n)
        {
            return string.Equals(n, NomeJson, StringComparison.OrdinalIgnoreCase) || n.StartsWith(".") || n.StartsWith("~$") || n.EndsWith(".tmp", StringComparison.OrdinalIgnoreCase)
                || string.Equals(n, "desktop.ini", StringComparison.OrdinalIgnoreCase) || string.Equals(n, "Thumbs.db", StringComparison.OrdinalIgnoreCase);
        }

        // caminhos completos dos arquivos da peca, STEP primeiro
        public string[] Arquivos() { return Legado ? new string[] { Step } : ArquivosDe(Dir); }
        static string[] ArquivosDe(string dir)
        {
            List<string> l = new List<string>();
            foreach (string f in Directory.GetFiles(dir)) if (!Ignorado(Path.GetFileName(f))) l.Add(f);
            l.Sort(delegate(string a, string b)
            {
                int x = Posto(a), y = Posto(b);
                return x != y ? x.CompareTo(y) : string.Compare(Path.GetFileName(a), Path.GetFileName(b), StringComparison.OrdinalIgnoreCase);
            });
            return l.ToArray();
        }

        // montagem: o peca.json guarda "partes" = [{arq, nome, qtd, pd, prod, qs, junto}]. Um arquivo comum e uma parte;
        // um STEP de montagem vira as pecas dele (pd = rotulo da PRODUCT_DEFINITION no STEP, prod = nome do produto, qs = quantidade no STEP).
        // junto = chave da parte em que esta foi juntada (a mesma peca que veio separada): ela some da lista e a quantidade soma na outra.
        public bool Montagem { get { return Meta.ContainsKey("partes"); } }
        public List<Parte> Partes() { return PartesDe(Arquivos(), LerPartes(Meta)); }
        static List<Parte> LerPartes(Dictionary<string, object> meta)
        {
            List<Parte> l = new List<Parte>(); object v;
            if (meta == null || !meta.TryGetValue("partes", out v) || v == null || v is string || !(v is IEnumerable)) return l;
            foreach (object o in (IEnumerable)v)
            {
                Dictionary<string, object> d = o as Dictionary<string, object>; if (d == null) continue;
                int q; if (!int.TryParse(Json.Str(d, "qtd"), out q)) q = 1;
                if (Json.Str(d, "arq") == "") continue;
                Parte p = new Parte(Json.Str(d, "arq"), Json.Str(d, "nome"), q);
                p.Pd = Json.Str(d, "pd"); p.Prod = Json.Str(d, "prod"); p.Junto = Json.Str(d, "junto");
                int qs; if (int.TryParse(Json.Str(d, "qs"), out qs) && qs > 0) p.Qs = qs;
                l.Add(p);
            }
            return l;
        }
        // as partes gravadas dos arquivos que existem, na ordem dos arquivos; arquivo sem parte gravada vira uma parte (o arquivo inteiro, quantidade 1)
        public static List<Parte> PartesDe(string[] arquivos, List<Parte> gravadas)
        {
            List<Parte> l = new List<Parte>();
            foreach (string a in arquivos)
            {
                string n = Path.GetFileName(a); bool achou = false;
                foreach (Parte x in gravadas) if (string.Equals(x.Arq, n, StringComparison.OrdinalIgnoreCase)) { Parte c = x.Copia(); c.Arq = n; l.Add(c); achou = true; }
                if (!achou) l.Add(new Parte(n, "", 1));
            }
            Fechar(l, null);
            return l;
        }
        // refaz as partes a partir dos arquivos (le os STEP de montagem com "ler"), mantendo o que a pessoa ja mudou: nome, juntadas e ajuste de quantidade
        public static List<Parte> Refazer(string[] caminhos, List<Parte> atuais, Func<string, List<PecaStep>> ler)
        {
            Dictionary<string, int> aj = Ajustes(atuais);
            List<Parte> r = new List<Parte>(); Dictionary<Parte, int> ajNovo = new Dictionary<Parte, int>();
            foreach (string c in caminhos)
            {
                string arq = Path.GetFileName(c);
                List<PecaStep> folhas = ler != null && StepLeitor.EhStep(c) ? ler(c) : null;
                List<Parte> novas = new List<Parte>();
                if (folhas == null) novas.Add(new Parte(arq, "", 1));
                else foreach (PecaStep ps in folhas) { Parte n = new Parte(arq, ps.Prod, ps.Qtd); n.Pd = ps.Pd; n.Prod = ps.Prod; n.Qs = Math.Max(1, ps.Qtd); novas.Add(n); }
                foreach (Parte n in novas)
                {
                    foreach (Parte v in atuais)
                        if (v.Chave == n.Chave) { n.Nome = v.Nome; n.Junto = v.Junto; int a; if (aj.TryGetValue(v.Chave, out a)) ajNovo[n] = a; break; }
                    r.Add(n);
                }
            }
            foreach (Parte n in r) { int a; ajNovo.TryGetValue(n, out a); n.Qtd = n.Qs + a; }
            Fechar(r, ajNovo);
            return r;
        }
        // quanto a pessoa mudou a quantidade de cada parte alem do STEP e das juntadas
        static Dictionary<string, int> Ajustes(List<Parte> l)
        {
            Dictionary<string, int> aj = new Dictionary<string, int>();
            foreach (Parte p in l)
            {
                int s = p.Qtd - p.Qs;
                if (p.Junto == "") foreach (Parte h in l) if (h.Junto == p.Chave) s -= h.Qtd;
                aj[p.Chave] = s;
            }
            return aj;
        }
        // junto so vale para uma parte visivel que existe; com ajustes != null recalcula as quantidades das partes que receberam juntadas
        static void Fechar(List<Parte> l, Dictionary<Parte, int> ajustes)
        {
            Dictionary<string, Parte> por = new Dictionary<string, Parte>();
            foreach (Parte p in l) if (!por.ContainsKey(p.Chave)) por[p.Chave] = p;
            foreach (Parte p in l) { Parte alvo; if (p.Junto != "" && (!por.TryGetValue(p.Junto, out alvo) || alvo == p)) p.Junto = ""; }
            foreach (Parte p in l) { Parte alvo; if (p.Junto != "" && por.TryGetValue(p.Junto, out alvo) && alvo.Junto != "") p.Junto = ""; }
            if (ajustes != null)
                foreach (Parte p in l)
                {
                    if (p.Junto != "") continue;
                    int s = p.Qtd; foreach (Parte h in l) if (h.Junto == p.Chave) s += h.Qtd;
                    p.Qtd = s;
                }
            foreach (Parte p in l) p.Qtd = Math.Max(1, Math.Min(999999, p.Qtd));
        }
        static List<object> PartesJson(List<Parte> l)
        {
            List<object> r = new List<object>();
            foreach (Parte p in l)
            {
                Dictionary<string, object> d = new Dictionary<string, object>(); d["arq"] = p.Arq; d["nome"] = p.Nome; d["qtd"] = p.Qtd;
                if (p.Pd != "") { d["pd"] = p.Pd; d["prod"] = p.Prod; d["qs"] = p.Qs; }
                if (p.Junto != "") d["junto"] = p.Junto;
                r.Add(d);
            }
            return r;
        }

        // nome valido para pasta do Windows
        public static string NomeSeguro(string s)
        {
            StringBuilder sb = new StringBuilder();
            foreach (char c in s) sb.Append(c < 32 || "<>:\"/\\|?*".IndexOf(c) >= 0 ? ' ' : c);
            string r = Regex.Replace(sb.ToString(), @"\s+", " ").Trim(' ', '.');
            if (r.Length > 80) r = r.Substring(0, 80).Trim(' ', '.');
            return r == "" ? "peca" : r;
        }

        // copia a foto para Pecas\_fotos. atual = foto que a peca ja tem ("" se nenhuma): so ela pode ser sobrescrita;
        // se o nome ja e de outra peca (mesmo nome em outro tipo), usa "nome (2).jpg", "nome (3).jpg"...
        static string CopiarFoto(string baseDir, string foto, string raiz, string atual)
        {
            if (foto == null || foto == "" || !File.Exists(foto)) return "";
            string dirFotos = Path.Combine(baseDir, "_fotos"); Directory.CreateDirectory(dirFotos);
            string ext = Path.GetExtension(foto), fn = raiz + ext, dest = Path.Combine(dirFotos, fn);
            string atualFull = atual != "" ? Path.Combine(baseDir, atual) : "";
            for (int i = 2; File.Exists(dest) && !(atualFull != "" && Igual(dest, atualFull)); i++) { fn = raiz + " (" + i + ")" + ext; dest = Path.Combine(dirFotos, fn); }
            if (!Igual(foto, dest)) File.Copy(foto, dest, true);
            return Path.Combine("_fotos", fn);          // no Windows: _fotos\nome.jpg
        }

        public static bool Existe(string pasta, string tipo, string nome)
        {
            return File.Exists(Path.Combine(Path.Combine(Path.Combine(BaseDe(pasta), tipo == "" ? "Outros" : tipo), NomeSeguro(nome)), NomeJson));
        }

        // cria a peca (pasta + arquivos + peca.json) e devolve o caminho do peca.json.
        // Se a peca ja existe: com anexar=true so acrescenta os arquivos (os dados dela ficam como estao); senao lanca excecao.
        public static string Criar(string pasta, string nome, string codigo, string fab, string grupo, string tipo, string link, string foto, string[] arquivos, bool anexar, bool substituir, out string aviso)
        {
            return Criar(pasta, nome, codigo, fab, grupo, tipo, link, foto, arquivos, anexar, substituir, null, out aviso);
        }
        // partes: null = peca comum; senao a peca e uma montagem (nome e quantidade de cada arquivo). Ao anexar a uma montagem, as partes novas entram nela.
        public static string Criar(string pasta, string nome, string codigo, string fab, string grupo, string tipo, string link, string foto, string[] arquivos, bool anexar, bool substituir, List<Parte> partes, out string aviso)
        {
            aviso = ""; if (tipo == "") tipo = "Outros";
            string baseDir = BaseDe(pasta), raiz = NomeSeguro(nome);
            string dir = Path.Combine(Path.Combine(baseDir, tipo), raiz), json = Path.Combine(dir, NomeJson);
            bool existe = File.Exists(json);
            if (existe && !anexar) throw new Exception("Já existe a peça '" + nome + "' no tipo '" + tipo + "'.");
            bool dirNovo = !Directory.Exists(dir);
            Directory.CreateDirectory(dir);
            List<string> puladas = new List<string>(); int copiados = 0;
            foreach (string arq in arquivos)
            {
                string n = Path.GetFileName(arq);
                if (Ignorado(n)) { puladas.Add(n + " (nome reservado)"); continue; }
                string dest = Path.Combine(dir, n);
                if (File.Exists(dest) && !substituir) { puladas.Add(n); continue; }
                File.Copy(arq, dest, true); copiados++;
            }
            if (!existe)
            {
                bool temArq = false; foreach (string f in Directory.GetFiles(dir)) if (!Ignorado(Path.GetFileName(f))) temArq = true;
                if (!temArq) { if (dirNovo) { try { Directory.Delete(dir, true); } catch { } } throw new Exception("Nenhum arquivo foi copiado."); }
                Dictionary<string, object> meta = new Dictionary<string, object>();
                meta["nome"] = nome; meta["codigo"] = codigo; meta["fab"] = fab; meta["grupo"] = grupo; meta["tipo"] = tipo; meta["link"] = link;
                meta["foto"] = CopiarFoto(baseDir, foto, raiz, "");
                meta["por"] = Environment.UserName; meta["data"] = DateTime.Now.ToString("yyyy-MM-dd");
                if (partes != null) meta["partes"] = PartesJson(PartesDe(ArquivosDe(dir), partes));
                File.WriteAllText(json, Json.S().Serialize(meta), new UTF8Encoding(true));
            }
            else if (partes != null && copiados > 0)
            {
                Dictionary<string, object> meta = Json.LerObj(json);
                if (meta.ContainsKey("partes"))
                {
                    List<Parte> l = LerPartes(meta);
                    l.RemoveAll(delegate(Parte x) { return partes.Exists(delegate(Parte np) { return string.Equals(x.Arq, np.Arq, StringComparison.OrdinalIgnoreCase); }); });
                    l.AddRange(partes);
                    meta["partes"] = PartesJson(PartesDe(ArquivosDe(dir), l));
                    File.WriteAllText(json, Json.S().Serialize(meta), new UTF8Encoding(true));
                }
            }
            if (puladas.Count > 0) aviso = "Não copiados: " + string.Join(", ", puladas.ToArray());
            return json;
        }

        // aplica a edicao (dados, arquivos a acrescentar/retirar, foto, tipo). Peca do formato antigo vira pasta. Leva a marcacao de estoque junto.
        // devolve o caminho do peca.json; lanca excecao com mensagem clara (e sem deixar a peca pela metade) se nao der.
        public string Aplicar(string nome, string codigo, string fab, string grupo, string tipo, string link, string fotoNova, bool tirarFoto, string[] adicionar, string[] remover, out string aviso)
        {
            return Aplicar(nome, codigo, fab, grupo, tipo, link, fotoNova, tirarFoto, adicionar, remover, Montagem ? LerPartes(Meta) : null, out aviso);
        }
        // partes: null = deixa de ser (ou continua nao sendo) montagem; senao nome e quantidade de cada arquivo (pelo nome do arquivo)
        public string Aplicar(string nome, string codigo, string fab, string grupo, string tipo, string link, string fotoNova, bool tirarFoto, string[] adicionar, string[] remover, List<Parte> partes, out string aviso)
        {
            aviso = ""; if (tipo == "") tipo = "Outros";
            string chaveAntiga = Chave;
            List<string> retirar = new List<string>();      // caminhos atuais que vao para a lixeira
            foreach (string a in Arquivos())
                foreach (string r in remover) if (string.Equals(Path.GetFileName(a), r, StringComparison.OrdinalIgnoreCase)) { retirar.Add(a); break; }
            List<string> novos = new List<string>();
            foreach (string a in adicionar)
            {
                if (!File.Exists(a)) throw new Exception("Não achei o arquivo " + a);
                if (Ignorado(Path.GetFileName(a))) throw new Exception("O arquivo '" + Path.GetFileName(a) + "' tem nome reservado e não pode entrar na peça.");
                novos.Add(a);
            }
            int ficam = Arquivos().Length - retirar.Count + novos.Count;
            if (ficam <= 0) throw new Exception("A peça precisa ter pelo menos um arquivo.");

            // a pasta acompanha o nome e o tipo (senao, depois de renomear, adicionar uma peca com o nome antigo cairia nesta pasta)
            string nomePasta = NomeSeguro(nome);
            string dirNovo = Path.Combine(Path.Combine(BaseDir, tipo), nomePasta);
            bool mover = Legado || !Igual(dirNovo, Dir);
            if (!mover) dirNovo = Dir;          // mesma pasta (ou so mudou maiuscula/minuscula, que o Windows nao distingue)
            else if (Directory.Exists(dirNovo)) throw new Exception("Já existe uma peça '" + nomePasta + "' no tipo '" + tipo + "'. Nada foi alterado.");

            if (Legado)
            {
                Directory.CreateDirectory(dirNovo);
                string novoStep = Path.Combine(dirNovo, Path.GetFileName(Step)), novoJson = Path.Combine(dirNovo, NomeJson);
                try { File.Move(Step, novoStep); File.Move(ArqJson, novoJson); }
                catch { if (File.Exists(novoStep) && !File.Exists(Step)) File.Move(novoStep, Step); throw; }
                for (int i = 0; i < retirar.Count; i++) if (Igual(retirar[i], Step)) retirar[i] = novoStep;
                Step = null; Legado = false; Dir = dirNovo; ArqJson = novoJson;
            }
            else if (mover)
            {
                Directory.CreateDirectory(Path.GetDirectoryName(dirNovo));
                string velho = Dir; Directory.Move(velho, dirNovo);
                for (int i = 0; i < retirar.Count; i++) retirar[i] = Path.Combine(dirNovo, Path.GetFileName(retirar[i]));
                Dir = dirNovo; ArqJson = Path.Combine(dirNovo, NomeJson);
            }

            List<string> naoTirados = new List<string>();
            foreach (string r in retirar) if (File.Exists(r)) { try { Lixeira(r); } catch { naoTirados.Add(Path.GetFileName(r)); } }
            foreach (string a in novos) File.Copy(a, Path.Combine(Dir, Path.GetFileName(a)), true);

            string foto = Json.Str(Meta, "foto"), velha = foto != "" ? Path.Combine(BaseDir, foto) : "";
            if (fotoNova != null && fotoNova != "")
            {
                string nova = CopiarFoto(BaseDir, fotoNova, nomePasta, foto);
                if (velha != "" && File.Exists(velha) && !Igual(velha, Path.Combine(BaseDir, nova))) { try { Lixeira(velha); } catch { } }
                foto = nova;
            }
            else if (tirarFoto) { if (velha != "" && File.Exists(velha)) { try { Lixeira(velha); } catch { } } foto = ""; }

            Meta["nome"] = nome; Meta["codigo"] = codigo; Meta["fab"] = fab; Meta["grupo"] = grupo; Meta["tipo"] = tipo; Meta["link"] = link; Meta["foto"] = foto;
            if (partes != null) Meta["partes"] = PartesJson(PartesDe(Arquivos(), partes)); else Meta.Remove("partes");
            File.WriteAllText(ArqJson, Json.S().Serialize(Meta), new UTF8Encoding(true));

            if (naoTirados.Count > 0) aviso = "Não consegui mandar para a Lixeira (estão abertos em outro programa?): " + string.Join(", ", naoTirados.ToArray()) + ". Eles continuam na pasta da peça; feche e tire de novo em \"editar\".";
            string chaveNova = EstoqueEquipe.Chave(tipo, nome, codigo, Ref);
            if (chaveNova != chaveAntiga)
                try { EstoqueEquipe.Mover(Pasta, chaveAntiga, chaveNova); }
                catch { aviso += (aviso != "" ? "\r\n\r\n" : "") + "A marcação de estoque desta peça não pôde ser levada para o novo nome (estoque.json ilegível agora). Marque de novo se precisar."; }
            return ArqJson;
        }

        // peca inteira (e a foto) para a lixeira
        public void Remover()
        {
            string foto = Json.Str(Meta, "foto");
            if (Legado) { Lixeira(Step); Lixeira(ArqJson); } else Lixeira(Dir);
            if (foto != "") { string fp = Path.Combine(BaseDir, foto); if (File.Exists(fp)) { try { Lixeira(fp); } catch { } } }      // a peca ja foi; foto presa nao e erro
        }

        // linha da peca para o catalogo (extras.js); null se a pasta ainda nao tem arquivos (Drive sincronizando)
        public static Dictionary<string, object> Linha(string pasta, string origem)
        {
            PecaEquipe p = Abrir(pasta, origem);
            string[] arqs = p.Arquivos();
            if (arqs.Length == 0) return null;
            string tipo = p.Tipo;
            string fab = Json.Str(p.Meta, "fab"); if (fab == "") fab = "Outro";
            string grupo = Json.Str(p.Meta, "grupo").Trim();
            string nome = p.Nome; if (p.Codigo != "") nome = p.Codigo + " - " + nome;
            string foto = "";
            if (Json.Str(p.Meta, "foto") != "")
            {
                string fp = Path.Combine(p.BaseDir, Json.Str(p.Meta, "foto"));
                if (File.Exists(fp)) { try { foto = new Uri(fp).AbsoluteUri; } catch { } }
            }
            List<object> fs = new List<object>(); List<object> exts = new List<object>(); double total = 0; StringBuilder nomes = new StringBuilder();
            List<Parte> partes = p.Montagem ? PartesDe(arqs, LerPartes(p.Meta)) : null;
            foreach (string a in arqs)
            {
                long len = new FileInfo(a).Length; total += len;
                string ext = Path.GetExtension(a).TrimStart('.').ToUpperInvariant(); if (ext == "STP") ext = "STEP";
                if (ext != "" && !exts.Contains(ext)) exts.Add(ext);
                Dictionary<string, object> fi = new Dictionary<string, object>();
                fi["n"] = Path.GetFileName(a); fi["e"] = ext; fi["s"] = len > 0 ? Math.Max(0.01, Math.Round(len / 1048576.0, 2)) : 0; fi["a"] = a;
                fs.Add(fi); nomes.Append(' ').Append(Path.GetFileName(a));
            }
            Dictionary<string, object> e = new Dictionary<string, object>();
            e["n"] = nome; e["p"] = "Equipe/" + tipo;
            e["s"] = total > 0 ? Math.Max(0.1, Math.Round(total / 1048576.0, 1)) : 0;      // arquivo pequeno (PDF, STL) nao fica sem tamanho no cartao
            e["i"] = foto; e["t"] = nome + " " + fab + " " + grupo + " equipe " + Json.Str(p.Meta, "por") + nomes.ToString();
            e["u"] = Json.Str(p.Meta, "link"); e["f"] = 0; e["m"] = grupo != "" ? grupo : fab; e["gr"] = grupo;
            e["v"] = fab; e["g"] = tipo; e["x"] = 1; e["b"] = Json.Str(p.Meta, "por");
            e["a"] = arqs[0]; e["o"] = p.Legado ? p.Step : p.ArqJson; e["fs"] = fs; e["ex"] = exts;
            if (partes != null)
            {
                // pt = partes visiveis: n nome, q quantidade, f arquivo, e extensao, d rotulo no STEP ("-" = o STEP inteiro; so em STEP, que da para virar STL)
                List<object> pt = new List<object>();
                foreach (Parte x in partes)
                {
                    if (x.Junto != "") continue;
                    Dictionary<string, object> d = new Dictionary<string, object>();
                    string ext = Path.GetExtension(x.Arq).TrimStart('.').ToUpperInvariant(); if (ext == "STP") ext = "STEP";
                    d["n"] = x.Nome; d["q"] = x.Qtd; d["f"] = x.Arq; d["e"] = ext;
                    if (StepLeitor.EhStep(x.Arq)) d["d"] = x.Pd != "" ? x.Pd : "-";
                    pt.Add(d); e["t"] = (string)e["t"] + " " + x.Nome;      // busca acha a montagem pelo nome das partes
                }
                e["mt"] = 1; e["pt"] = pt;
            }
            return e;
        }
    }

    // ------------------------------------------------------------------ remover peca da equipe
    static class Remover
    {
        public static void Rodar(string arquivo)
        {
            string titulo = "Remover peça - FTC_CAD";
            string pasta = Cfg.PastaEquipe();
            if (pasta == null) { Tema.Msg("A pasta da equipe não está configurada.", titulo, MessageBoxButtons.OK, MessageBoxIcon.Warning); return; }
            PecaEquipe p;
            try { p = PecaEquipe.Abrir(pasta, arquivo); }
            catch (Exception ex) { Tema.Msg(ex.Message, titulo, MessageBoxButtons.OK, MessageBoxIcon.Warning); return; }
            int n = p.Arquivos().Length;
            if (Tema.Msg("Remover a peça '" + p.Nome + "'" + (n > 1 ? " e seus " + n + " arquivos" : "") + "?\r\n\r\n" + (n > 1 ? "A pasta" : "O arquivo") + " vai para a Lixeira e some do catálogo de toda a equipe quando o Google Drive sincronizar.",
                titulo, MessageBoxButtons.YesNo, MessageBoxIcon.Warning) != DialogResult.Yes) return;
            try { p.Remover(); }
            catch (Exception ex) { Tema.Msg(ex.Message, titulo, MessageBoxButtons.OK, MessageBoxIcon.Warning); try { Listas.Extras(); } catch { } return; }
            Listas.Extras(); try { Listas.Estoque(); } catch { }
            Tema.Msg("Peça removida. O catálogo se atualiza sozinho ao voltar para a janela dele (ou aperte F5).", titulo, MessageBoxButtons.OK, MessageBoxIcon.Information);
        }
    }

    // ------------------------------------------------------------------ partes de um STEP de montagem
    // le so a estrutura do STEP (PRODUCT -> PRODUCT_DEFINITION_FORMATION -> PRODUCT_DEFINITION e NEXT_ASSEMBLY_USAGE_OCCURRENCE),
    // sem a geometria. Pecas-folha = definicoes que nunca sao "pai" de outra; a quantidade multiplica pelas submontagens.
    // Quando o STEP tem um produto so (ou uma montagem com uma peca so) feito de varios corpos (ex.: Driver Hub da REV, exportado
    // como um produto com 31 MANIFOLD_SOLID_BREP), cada corpo vira uma parte: Pd = rotulo do corpo, que o conversor le sozinho.
    class PecaStep { public string Pd, Prod; public int Qtd; }
    static class StepLeitor
    {
        static readonly string[] Tipos = { "PRODUCT", "PRODUCT_DEFINITION_FORMATION", "PRODUCT_DEFINITION_FORMATION_WITH_SPECIFIED_SOURCE", "PRODUCT_DEFINITION", "PRODUCT_DEFINITION_WITH_ASSOCIATED_DOCUMENTS", "NEXT_ASSEMBLY_USAGE_OCCURRENCE",
            "PRODUCT_DEFINITION_SHAPE", "SHAPE_DEFINITION_REPRESENTATION", "SHAPE_REPRESENTATION_RELATIONSHIP", "MANIFOLD_SOLID_BREP", "BREP_WITH_VOIDS" };
        static bool Quer(string tipo)
        {
            if (Array.IndexOf(Tipos, tipo) >= 0) return true;
            return tipo.EndsWith("SHAPE_REPRESENTATION") && tipo != "CONTEXT_DEPENDENT_SHAPE_REPRESENTATION";     // ADVANCED_BREP_SHAPE_REPRESENTATION, SHAPE_REPRESENTATION...
        }
        public static bool EhStep(string arq) { string e = Path.GetExtension(arq).ToLowerInvariant(); return e == ".step" || e == ".stp"; }

        // null = nao tem 2 partes ou mais (peca unica, ou nao deu para ler); senao as partes na ordem do arquivo
        public static List<PecaStep> Folhas(string caminho)
        {
            try { using (StreamReader sr = new StreamReader(caminho, Encoding.UTF8, true, 1 << 16)) return Folhas(sr); }
            catch { return null; }
        }
        public static List<PecaStep> Folhas(TextReader tr)
        {
            Dictionary<string, string> prodNome = new Dictionary<string, string>();     // #PRODUCT -> nome
            Dictionary<string, string> formProd = new Dictionary<string, string>();     // #FORMATION -> #PRODUCT
            Dictionary<string, string> defForm = new Dictionary<string, string>();      // #DEFINITION -> #FORMATION
            List<string[]> usos = new List<string[]>();                                 // [pai, filho]
            List<string> ordem = new List<string>();
            Dictionary<string, string> formaDef = new Dictionary<string, string>();     // #PRODUCT_DEFINITION_SHAPE -> #DEFINITION
            List<string[]> sdr = new List<string[]>();                                  // [#PRODUCT_DEFINITION_SHAPE, #representacao]
            Dictionary<string, List<string>> itens = new Dictionary<string, List<string>>();   // #representacao -> itens
            List<string[]> rel = new List<string[]>();                                  // representacoes ligadas (sem transformacao)
            Dictionary<string, string> corpo = new Dictionary<string, string>();        // #corpo (solido) -> nome
            foreach (KeyValuePair<string, string[]> en in Entidades(tr))
            {
                string id = en.Key; string[] a = en.Value; string tipo = a[0];
                if (tipo == "PRODUCT" && a.Length >= 3) { string n = Texto(a[2]); if (n.Trim() == "") n = Texto(a[1]); prodNome[id] = n.Trim(); }
                else if (tipo.StartsWith("PRODUCT_DEFINITION_FORMATION") && a.Length >= 4) formProd[id] = a[3].Trim();
                else if (tipo == "PRODUCT_DEFINITION_SHAPE") { if (a.Length >= 4) formaDef[id] = a[3].Trim(); }
                else if (tipo.StartsWith("PRODUCT_DEFINITION") && a.Length >= 4) { defForm[id] = a[3].Trim(); ordem.Add(id); }
                else if (tipo == "NEXT_ASSEMBLY_USAGE_OCCURRENCE" && a.Length >= 6) usos.Add(new string[] { a[4].Trim(), a[5].Trim() });
                else if (tipo == "SHAPE_DEFINITION_REPRESENTATION" && a.Length >= 3) sdr.Add(new string[] { a[1].Trim(), a[2].Trim() });
                else if (tipo == "SHAPE_REPRESENTATION_RELATIONSHIP" && a.Length >= 5) rel.Add(new string[] { a[3].Trim(), a[4].Trim() });
                else if (tipo == "MANIFOLD_SOLID_BREP" || tipo == "BREP_WITH_VOIDS") { if (a.Length >= 2) corpo[id] = Texto(a[1]).Trim(); }
                else if (tipo.EndsWith("SHAPE_REPRESENTATION") && a.Length >= 3) itens[id] = Rotulos(a[2]);
            }
            HashSet<string> pais = new HashSet<string>(), filhos = new HashSet<string>();
            foreach (string[] u in usos) { pais.Add(u[0]); filhos.Add(u[1]); }
            Dictionary<string, long> qtd = new Dictionary<string, long>();
            List<string> folhas = new List<string>(); List<long> qs = new List<long>();
            foreach (string pd in ordem)
            {
                if (usos.Count > 0 && (!filhos.Contains(pd) || pais.Contains(pd))) continue;
                long q = usos.Count == 0 ? 1 : Quantidade(pd, usos, filhos, qtd, new HashSet<string>());
                if (q <= 0) continue;
                folhas.Add(pd); qs.Add(q);
            }
            List<PecaStep> r = new List<PecaStep>();
            Dictionary<string, int> vistos = new Dictionary<string, int>();
            if (folhas.Count == 1)
            {
                // uma peca so: se ela tem varios corpos, cada corpo e uma parte
                string nomeProd = NomeDe(folhas[0], defForm, formProd, prodNome);
                foreach (string c in Corpos(folhas[0], formaDef, sdr, itens, rel, corpo))
                {
                    string n = corpo[c]; if (n == "" || n.ToUpperInvariant() == "NONE") n = nomeProd;
                    Juntar(r, vistos, c, n, qs[0]);
                }
                return r.Count > 1 ? r : null;
            }
            for (int i = 0; i < folhas.Count; i++) Juntar(r, vistos, folhas[i], NomeDe(folhas[i], defForm, formProd, prodNome), qs[i]);
            return r.Count > 1 ? r : null;
        }
        static void Juntar(List<PecaStep> r, Dictionary<string, int> vistos, string pd, string nome, long q)
        {
            int k; vistos.TryGetValue(nome, out k); vistos[nome] = ++k;        // nomes repetidos ficam "nome [2]" para continuarem distintos
            PecaStep p = new PecaStep(); p.Pd = pd; p.Prod = k > 1 ? nome + " [" + k + "]" : nome; p.Qtd = (int)Math.Min(q, 999999); r.Add(p);
        }
        static string NomeDe(string pd, Dictionary<string, string> defForm, Dictionary<string, string> formProd, Dictionary<string, string> prodNome)
        {
            string form, prod, nome = "";
            if (defForm.TryGetValue(pd, out form) && formProd.TryGetValue(form, out prod)) prodNome.TryGetValue(prod, out nome);
            return string.IsNullOrEmpty(nome) ? "Peça " + pd.Substring(1) : nome;
        }
        // corpos (solidos) da forma de uma definicao, na ordem dos itens: representacao dela e as ligadas a ela sem transformacao
        // (nao entra na representacao de outra definicao)
        static List<string> Corpos(string pd, Dictionary<string, string> formaDef, List<string[]> sdr, Dictionary<string, List<string>> itens, List<string[]> rel, Dictionary<string, string> corpo)
        {
            Dictionary<string, string> dono = new Dictionary<string, string>();       // #representacao -> #definicao
            foreach (string[] x in sdr) { string d; if (formaDef.TryGetValue(x[0], out d) && !dono.ContainsKey(x[1])) dono[x[1]] = d; }
            List<string> fila = new List<string>(); HashSet<string> visto = new HashSet<string>();
            foreach (KeyValuePair<string, string> x in dono) if (x.Value == pd && visto.Add(x.Key)) fila.Add(x.Key);
            List<string> r = new List<string>(); HashSet<string> ja = new HashSet<string>();
            for (int i = 0; i < fila.Count; i++)
            {
                List<string> its; if (itens.TryGetValue(fila[i], out its)) foreach (string it in its) if (corpo.ContainsKey(it) && ja.Add(it)) r.Add(it);
                foreach (string[] x in rel)
                {
                    string outra = x[0] == fila[i] ? x[1] : x[1] == fila[i] ? x[0] : null; string d;
                    if (outra == null || (dono.TryGetValue(outra, out d) && d != pd)) continue;
                    if (visto.Add(outra)) fila.Add(outra);
                }
            }
            return r;
        }
        static List<string> Rotulos(string arg)
        {
            List<string> r = new List<string>();
            for (int i = 0; i < arg.Length; i++)
            {
                if (arg[i] != '#') continue;
                int j = i + 1; while (j < arg.Length && char.IsDigit(arg[j])) j++;
                if (j > i + 1) r.Add(arg.Substring(i, j - i));
                i = j - 1;
            }
            return r;
        }
        static long Quantidade(string pd, List<string[]> usos, HashSet<string> filhos, Dictionary<string, long> memo, HashSet<string> caminho)
        {
            long v; if (memo.TryGetValue(pd, out v)) return v;
            if (!filhos.Contains(pd)) return 1;                 // raiz
            if (!caminho.Add(pd)) return 0;                     // ciclo (arquivo estragado)
            long s = 0;
            foreach (string[] u in usos) if (u[1] == pd) s += Quantidade(u[0], usos, filhos, memo, caminho);
            caminho.Remove(pd);
            memo[pd] = s; return s;
        }

        // entidades simples da secao DATA cujo tipo interessa: (#id, [tipo, arg1, arg2...]); pula as outras sem guardar o texto
        static IEnumerable<KeyValuePair<string, string[]>> Entidades(TextReader tr)
        {
            StringBuilder sb = new StringBuilder(); bool str = false, pular = false, coment = false, dados = false; int c, ant = 0;
            while ((c = tr.Read()) >= 0)
            {
                char ch = (char)c;
                if (coment) { if (ant == '*' && ch == '/') { coment = false; ch = ' '; } ant = ch; continue; }
                if (!str && ant == '/' && ch == '*') { coment = true; if (!pular && sb.Length > 0) sb.Length--; ant = 0; continue; }
                ant = ch;
                if (ch == '\'') str = !str;
                if (!str && ch == ';')
                {
                    string s = pular ? null : sb.ToString().Trim();
                    sb.Length = 0; pular = false;
                    if (s == null) continue;
                    if (!dados) { if (s == "DATA") dados = true; continue; }
                    KeyValuePair<string, string[]> e;
                    if (Entidade(s, out e)) yield return e;
                    continue;
                }
                if (pular) continue;
                sb.Append(ch);
                // ja da para saber o tipo? (#123 = TIPO ( ...)
                if (dados && !str && ch == '(' && sb.Length < 200)
                {
                    string ini = sb.ToString(); int eq = ini.IndexOf('=');
                    if (eq > 0 && ini.IndexOf('(') == ini.Length - 1)
                    {
                        string tipo = ini.Substring(eq + 1, ini.Length - eq - 2).Trim();
                        if (!Quer(tipo)) pular = true;
                    }
                }
            }
        }
        static bool Entidade(string s, out KeyValuePair<string, string[]> e)
        {
            e = new KeyValuePair<string, string[]>();
            int eq = s.IndexOf('='); if (eq <= 0 || s[0] != '#') return false;
            int ab = s.IndexOf('(', eq); if (ab < 0 || !s.EndsWith(")")) return false;
            string tipo = s.Substring(eq + 1, ab - eq - 1).Trim();
            if (!Quer(tipo)) return false;
            List<string> a = new List<string>(); a.Add(tipo);
            int prof = 0; bool str = false; StringBuilder cur = new StringBuilder();
            for (int i = ab + 1; i < s.Length - 1; i++)
            {
                char ch = s[i];
                if (ch == '\'') str = !str;
                if (!str && ch == '(') prof++;
                if (!str && ch == ')') prof--;
                if (!str && prof == 0 && ch == ',') { a.Add(cur.ToString()); cur.Length = 0; continue; }
                cur.Append(ch);
            }
            a.Add(cur.ToString());
            e = new KeyValuePair<string, string[]>(s.Substring(0, eq).Trim(), a.ToArray());
            return true;
        }
        // 'texto' do STEP -> string (aspas dobradas, \X2\hhhh\X0\, \X\hh, \S\c)
        public static string Texto(string arg)
        {
            string s = arg.Trim();
            if (s.Length < 2 || s[0] != '\'' || s[s.Length - 1] != '\'') return "";
            s = s.Substring(1, s.Length - 2).Replace("''", "'");
            StringBuilder r = new StringBuilder();
            for (int i = 0; i < s.Length; i++)
            {
                if (s[i] == '\\' && i + 3 < s.Length)
                {
                    if (s.Substring(i, 4) == "\\X2\\")
                    {
                        int fim = s.IndexOf("\\X0\\", i + 4); if (fim < 0) fim = s.Length;
                        string hex = s.Substring(i + 4, fim - i - 4);
                        for (int k = 0; k + 4 <= hex.Length; k += 4) { int v; if (int.TryParse(hex.Substring(k, 4), System.Globalization.NumberStyles.HexNumber, null, out v)) r.Append((char)v); }
                        i = Math.Min(s.Length, fim + 4) - 1; continue;
                    }
                    if (s.Substring(i, 3) == "\\X\\" && i + 4 < s.Length)
                    {
                        int v; if (int.TryParse(s.Substring(i + 3, 2), System.Globalization.NumberStyles.HexNumber, null, out v)) { r.Append((char)v); i += 4; continue; }
                    }
                    if (s.Substring(i, 3) == "\\S\\") { r.Append((char)(s[i + 3] + 128)); i += 3; continue; }
                }
                if (s[i] == '\\' && i + 1 < s.Length && s[i + 1] == '\\') { r.Append('\\'); i++; continue; }
                r.Append(s[i]);
            }
            return r.ToString();
        }
    }

    // parte de uma montagem da equipe: o arquivo (nome dentro da pasta da peca), o nome da parte e quantas vao na montagem.
    // De um STEP de montagem: Pd = rotulo da peca dentro do STEP (#123), Prod = nome do produto no STEP, Qs = quantidade que o STEP diz.
    // Junto = chave da parte em que esta foi juntada ("" = parte normal).
    class Parte
    {
        public string Arq, Nome, Pd = "", Prod = "", Junto = ""; public int Qtd, Qs = 1;
        public Parte(string arq, string nome, int qtd)
        {
            Arq = arq; Nome = (nome ?? "").Trim(); Qtd = Math.Max(1, Math.Min(999999, qtd));
            if (Nome == "") Nome = Path.GetFileNameWithoutExtension(arq);
        }
        public string Chave { get { return Arq.ToLowerInvariant() + "|" + Prod; } }
        public Parte Copia() { Parte c = new Parte(Arq, Nome, Qtd); c.Pd = Pd; c.Prod = Prod; c.Junto = Junto; c.Qs = Qs; return c; }
    }

    // item da lista de arquivos nas janelas de adicionar/editar
    class ArqItem
    {
        public string Nome, Caminho; public bool Novo; public long Bytes;
        public ArqItem(string caminho, bool novo) { Caminho = caminho; Nome = Path.GetFileName(caminho); Novo = novo; try { Bytes = new FileInfo(caminho).Length; } catch { } }
        public override string ToString()
        {
            return Nome + "   (" + (Bytes >= 1048576 ? (Bytes / 1048576.0).ToString("0.0") + " MB" : Math.Max(1, Bytes / 1024) + " KB") + ")" + (Novo ? "   [novo]" : "");
        }
    }

    // montagem: marca + resumo + botao "Partes..." embaixo da lista de arquivos. As partes sao refeitas sempre que a lista de arquivos muda
    // (um STEP de montagem vira as pecas dele), mantendo os nomes, as juntadas e as quantidades que a pessoa mudou.
    class EditorPartes
    {
        readonly ListBox lst; readonly CheckBox chk; readonly Label lbl; readonly Button btn;
        List<Parte> partes;
        readonly Dictionary<string, KeyValuePair<DateTime, List<PecaStep>>> cache = new Dictionary<string, KeyValuePair<DateTime, List<PecaStep>>>();
        public Action Mudou = delegate { };
        public EditorPartes(Form f, ListBox lista, int y, bool montagem, List<Parte> iniciais)
        {
            lst = lista; partes = iniciais ?? new List<Parte>();
            chk = Tema.Marca(f, "Montagem: as partes vêm do STEP, com nome e quantidade", 20, y, 520); chk.Checked = montagem;
            lbl = Tema.Rotulo(f, "", 20, y + 31, 400, 22);
            btn = Tema.Botao_(f, "Partes...", 430, y + 27, 110, 28, false);
            chk.CheckedChanged += delegate { Atualizar(); Mudou(); };
            btn.Click += delegate { if (new JanelaPartes(partes).Mostrar(f)) Resumo(); };
            lbl.Visible = btn.Visible = chk.Checked; Resumo();      // as partes sao refeitas no primeiro Atualizar (depois de encher a lista)
        }
        public bool Ligado { get { return chk.Checked; } }
        // arquivos que acabaram de entrar na lista: se algum e um STEP de montagem, liga "Montagem" sozinho (a pessoa pode desligar)
        public void Novos(IEnumerable<string> caminhos)
        {
            if (chk.Checked) return;
            Cursor ant = Cursor.Current; Cursor.Current = Cursors.WaitCursor;
            try { foreach (string c in caminhos) if (StepLeitor.EhStep(c) && Ler(c) != null) { chk.Checked = true; return; } }
            finally { Cursor.Current = ant; }
        }
        List<PecaStep> Ler(string caminho)
        {
            DateTime t; try { t = File.GetLastWriteTimeUtc(caminho); } catch { return null; }
            KeyValuePair<DateTime, List<PecaStep>> c;
            if (cache.TryGetValue(caminho, out c) && c.Key == t) return c.Value;
            List<PecaStep> l = StepLeitor.Folhas(caminho); cache[caminho] = new KeyValuePair<DateTime, List<PecaStep>>(t, l); return l;
        }
        // chamar depois de mexer na lista de arquivos
        public void Atualizar()
        {
            lbl.Visible = btn.Visible = chk.Checked;
            if (!chk.Checked) return;
            List<string> cam = new List<string>(); foreach (object o in lst.Items) cam.Add(((ArqItem)o).Caminho);
            Cursor ant = Cursor.Current; Cursor.Current = Cursors.WaitCursor;
            try { partes = PecaEquipe.Refazer(cam.ToArray(), partes, Ler); } finally { Cursor.Current = ant; }
            Resumo();
        }
        void Resumo()
        {
            int n = 0, t = 0; foreach (Parte p in partes) if (p.Junto == "") { n++; t += p.Qtd; }
            lbl.Text = n == 0 ? "Sem partes (adicione os arquivos)" : n + (n > 1 ? " partes" : " parte") + " · " + t + (t > 1 ? " peças" : " peça") + " no total";
            btn.Enabled = n > 0;
        }
        // null se nao for montagem
        public List<Parte> Partes()
        {
            if (!chk.Checked) return null;
            List<Parte> l = new List<Parte>(); foreach (Parte p in partes) l.Add(p.Copia()); return l;
        }
    }

    // janela das partes: nome e quantidade de cada uma; "Juntar" quando a mesma peca veio separada (soma as quantidades); "Separar" desfaz
    class JanelaPartes
    {
        readonly List<Parte> orig; List<Parte> l;
        public JanelaPartes(List<Parte> partes) { orig = partes; }
        static List<Parte> Juntadas(List<Parte> l, Parte p) { return l.FindAll(delegate(Parte h) { return h.Junto == p.Chave; }); }
        public static void Juntar(List<Parte> l, List<Parte> sel)
        {
            if (sel.Count < 2) return;
            Parte alvo = sel[0];
            for (int i = 1; i < sel.Count; i++)
            {
                Parte o = sel[i]; int hq = 0;
                foreach (Parte h in Juntadas(l, o)) { h.Junto = alvo.Chave; hq += h.Qtd; }
                o.Qtd = Math.Max(1, o.Qtd - hq); o.Junto = alvo.Chave;
                alvo.Qtd += o.Qtd + hq;
            }
        }
        public static void Separar(List<Parte> l, Parte p)
        {
            foreach (Parte h in Juntadas(l, p)) { p.Qtd -= h.Qtd; h.Junto = ""; }
            p.Qtd = Math.Max(1, p.Qtd);
        }
        public bool Mostrar(IWin32Window dono)
        {
            l = new List<Parte>(); foreach (Parte p in orig) l.Add(p.Copia());
            Form f = Tema.Janela("Partes da montagem - FTC_CAD", 600, 520);
            Tema.Rotulo(f, "Partes (selecione várias com Ctrl ou Shift para juntar)", 20, 12, 560, 20);
            ListBox lst = Tema.Lista(f, 20, 34, 560, 300); lst.SelectionMode = SelectionMode.MultiExtended;
            Tema.Rotulo(f, "Nome", 20, 349, 50, 22);
            TextBox txt = Tema.Caixa(f, 74, 346, 330);
            Tema.Rotulo(f, "Qtd.", 418, 349, 36, 22);
            NumericUpDown num = new NumericUpDown(); num.SetBounds(456, 346, 124, 26); num.Minimum = 1; num.Maximum = 999999;
            num.BackColor = Tema.Campo; num.ForeColor = Tema.Texto; num.BorderStyle = BorderStyle.FixedSingle; f.Controls.Add(num);
            Button bJ = Tema.Botao_(f, "Juntar selecionadas", 20, 384, 180, 28, false);
            Button bS = Tema.Botao_(f, "Separar", 210, 384, 110, 28, true);
            Label dica = Tema.Rotulo(f, "Juntar: quando a mesma peça veio como partes diferentes. As quantidades somam e o nome fica o da primeira selecionada.", 20, 420, 560, 40); dica.ForeColor = Tema.Suave;
            Button ok = Tema.Botao_(f, "OK", 340, 474, 120, 30, false);
            Button cancel = Tema.Botao_(f, "Cancelar", 470, 474, 110, 30, true);
            bool ocupado = false;
            Func<Parte, string> texto = delegate(Parte p)
            {
                List<string> js = new List<string>(); foreach (Parte h in Juntadas(l, p)) js.Add(h.Nome);
                return p.Qtd + "×  " + p.Nome + (js.Count > 0 ? "   (+ " + string.Join(", ", js.ToArray()) + ")" : "") + "   —   " + p.Arq;
            };
            Action encher = null, carregar = null;
            encher = delegate
            {
                ocupado = true;
                List<Parte> sel = new List<Parte>(); foreach (object o in lst.SelectedItems) sel.Add((Parte)((KeyValuePair<Parte, string>)o).Key);
                lst.BeginUpdate(); lst.Items.Clear(); lst.DisplayMember = "Value";
                foreach (Parte p in l) if (p.Junto == "") lst.Items.Add(new KeyValuePair<Parte, string>(p, texto(p)));
                for (int i = 0; i < lst.Items.Count; i++) if (sel.Contains(((KeyValuePair<Parte, string>)lst.Items[i]).Key)) lst.SetSelected(i, true);
                if (lst.SelectedIndices.Count == 0 && lst.Items.Count > 0) lst.SelectedIndex = 0;
                lst.EndUpdate(); ocupado = false; carregar();
            };
            Func<List<Parte>> selecionadas = delegate
            {
                List<Parte> s = new List<Parte>(); foreach (int i in lst.SelectedIndices) s.Add(((KeyValuePair<Parte, string>)lst.Items[i]).Key); return s;
            };
            carregar = delegate
            {
                List<Parte> s = selecionadas(); Parte p = s.Count == 1 ? s[0] : null;
                ocupado = true;
                txt.Enabled = num.Enabled = p != null;
                txt.Text = p != null ? p.Nome : ""; num.Value = p != null ? Math.Max(1, Math.Min(999999, p.Qtd)) : 1;
                ocupado = false;
                bJ.Enabled = s.Count >= 2; bS.Enabled = p != null && Juntadas(l, p).Count > 0;
            };
            Action gravar = delegate
            {
                if (ocupado) return;
                List<Parte> s = selecionadas(); if (s.Count != 1) return;
                s[0].Nome = txt.Text.Trim() != "" ? txt.Text.Trim() : s[0].Nome; s[0].Qtd = (int)num.Value;
                int i = lst.SelectedIndex; ocupado = true; lst.Items[i] = new KeyValuePair<Parte, string>(s[0], texto(s[0])); lst.SetSelected(i, true); ocupado = false;
            };
            lst.SelectedIndexChanged += delegate { if (!ocupado) carregar(); };
            txt.TextChanged += delegate { gravar(); };
            num.ValueChanged += delegate { gravar(); };
            bJ.Click += delegate { Juntar(l, selecionadas()); encher(); };
            bS.Click += delegate { List<Parte> s = selecionadas(); if (s.Count == 1) Separar(l, s[0]); encher(); };
            bool aceito = false;
            ok.Click += delegate { aceito = true; f.Close(); };
            cancel.Click += delegate { f.Close(); };
            encher();
            f.ShowDialog(dono);
            if (!aceito) return false;
            orig.Clear(); orig.AddRange(l);
            return true;
        }
    }

    static class FiltrosArquivo
    {
        public const string Todos = "Todos os arquivos (*.*)|*.*|Modelos STEP (*.step;*.stp)|*.step;*.stp|Fusion e outros CAD (*.f3d;*.f3z;*.iges;*.igs;*.sldprt;*.sldasm;*.ipt;*.iam;*.dwg;*.dxf)|*.f3d;*.f3z;*.iges;*.igs;*.sldprt;*.sldasm;*.ipt;*.iam;*.dwg;*.dxf|Malhas 3D (*.stl;*.obj;*.3mf)|*.stl;*.obj;*.3mf|Desenhos e imagens (*.pdf;*.png;*.jpg;*.jpeg)|*.pdf;*.png;*.jpg;*.jpeg";
    }

    // ------------------------------------------------------------------ adicionar peca da equipe
    static class Adicionar
    {
        public static readonly string[] Tipos = new string[] {
            "Colares e acopladores", "Correias e polias", "Correntes e coroas", "Cubos", "Dobradiças e molas", "Eixos e tubos", "Eletrônica", "Engrenagens",
            "Espaçadores e arruelas", "Esteiras", "Ferramentas", "Guias, slides e articulações", "Motores e caixas de redução", "Parafusos", "Placas e painéis", "Porcas",
            "Rodas e pneus", "Rolamentos", "Servos", "Suportes e bases", "Vigas e perfis", "Outros" };

        public static void Rodar()
        {
            string titulo = "Adicionar peça - FTC_CAD";
            string pasta = Cfg.PastaEquipe();
            if (pasta == null) pasta = Cfg.PedirPastaEquipe(titulo);
            if (pasta == null) return;
            string pastaEq = pasta;
            Form f = Tema.Janela(titulo, 560, 612);
            Tema.Rotulo(f, "Arquivos da peça (qualquer tipo: STEP, F3D, STL, PDF...)", 20, 12, 520, 20);
            ListBox lst = Tema.Lista(f, 20, 34, 400, 88);
            Button btnArq = Tema.Botao_(f, "Adicionar...", 430, 34, 110, 28, false);
            Button btnTirar = Tema.Botao_(f, "Tirar", 430, 68, 110, 28, true);
            CheckBox chkSep = Tema.Marca(f, "Criar uma peça para cada arquivo (em vez de uma peça com todos)", 20, 158, 520); chkSep.Visible = false;
            EditorPartes ed = new EditorPartes(f, lst, 128, false, null);
            Tema.Rotulo(f, "Nome da peça", 20, 190, 520, 20);
            TextBox txtNome = Tema.Caixa(f, 20, 212, 520);
            Tema.Rotulo(f, "Código (opcional, ex.: 2101-0006-0001)", 20, 248, 520, 20);
            TextBox txtCod = Tema.Caixa(f, 20, 270, 520);
            Tema.Rotulo(f, "Fabricante", 20, 306, 250, 20);
            ComboBox cmbFab = Tema.Combo(f, 20, 328, 250, true); cmbFab.Items.AddRange(new object[] { "goBILDA", "REV", "AndyMark", "Outro" }); cmbFab.Text = "Outro";
            Tema.Rotulo(f, "Tipo de peça", 290, 306, 250, 20);
            ComboBox cmbTipo = Tema.Combo(f, 290, 328, 250, false); cmbTipo.Items.AddRange(Tipos); cmbTipo.SelectedItem = "Outros";
            Tema.Rotulo(f, "Grupo (opcional): aparece junto dos fabricantes e como etiqueta", 20, 364, 520, 20);
            ComboBox cmbGrupo = Tema.Combo(f, 20, 386, 520, true);
            try { foreach (string g in Listas.Grupos(pastaEq)) cmbGrupo.Items.Add(g); } catch { }
            Tema.Rotulo(f, "Link da página do produto (opcional)", 20, 422, 520, 20);
            TextBox txtLink = Tema.Caixa(f, 20, 444, 520);
            Tema.Rotulo(f, "Foto da peça (opcional, .jpg ou .png)", 20, 480, 520, 20);
            TextBox txtFoto = Tema.Caixa(f, 20, 502, 400); txtFoto.ReadOnly = true;
            Button btnFoto = Tema.Botao_(f, "Procurar...", 430, 501, 110, 28, false);
            Label lp = Tema.Rotulo(f, "Pasta da equipe: " + pastaEq, 20, 540, 520, 20); lp.ForeColor = Tema.Suave;
            Button ok = Tema.Botao_(f, "Adicionar", 300, 570, 120, 30, false);
            Button cancel = Tema.Botao_(f, "Cancelar", 430, 570, 110, 30, true);
            cancel.Click += delegate { f.Close(); };

            Action atualizar = delegate
            {
                chkSep.Visible = lst.Items.Count > 1 && !ed.Ligado;
                bool sep = chkSep.Visible && chkSep.Checked;
                txtNome.Enabled = txtCod.Enabled = txtFoto.Enabled = btnFoto.Enabled = !sep;
                if (lst.Items.Count == 1 && txtNome.Text == "") txtNome.Text = Path.GetFileNameWithoutExtension(((ArqItem)lst.Items[0]).Nome);
            };
            chkSep.CheckedChanged += delegate { atualizar(); };
            ed.Mudou = delegate { atualizar(); };
            btnArq.Click += delegate
            {
                using (OpenFileDialog d = new OpenFileDialog())
                {
                    d.Filter = FiltrosArquivo.Todos; d.Multiselect = true;
                    if (d.ShowDialog() != DialogResult.OK) return;
                    foreach (string a in d.FileNames)
                    {
                        bool ja = false; foreach (object o in lst.Items) if (string.Equals(((ArqItem)o).Nome, Path.GetFileName(a), StringComparison.OrdinalIgnoreCase)) ja = true;
                        if (!ja) lst.Items.Add(new ArqItem(a, true));
                    }
                    ed.Novos(d.FileNames); ed.Atualizar(); atualizar();
                }
            };
            btnTirar.Click += delegate
            {
                for (int i = lst.SelectedIndices.Count - 1; i >= 0; i--) lst.Items.RemoveAt(lst.SelectedIndices[i]);
                ed.Atualizar(); atualizar();
            };
            btnFoto.Click += delegate
            {
                using (OpenFileDialog d = new OpenFileDialog()) { d.Filter = "Imagens (*.jpg;*.jpeg;*.png)|*.jpg;*.jpeg;*.png"; if (d.ShowDialog() == DialogResult.OK) txtFoto.Text = d.FileName; }
            };
            ok.Click += delegate
            {
                if (lst.Items.Count == 0) { Tema.Msg("Escolha pelo menos um arquivo.", titulo, MessageBoxButtons.OK, MessageBoxIcon.Warning); return; }
                bool sep = chkSep.Visible && chkSep.Checked;
                if (!sep && txtNome.Text.Trim() == "") { Tema.Msg("Digite o nome da peça.", titulo, MessageBoxButtons.OK, MessageBoxIcon.Warning); return; }
                string tipo = Convert.ToString(cmbTipo.SelectedItem);
                List<string> arqs = new List<string>(); foreach (object o in lst.Items) arqs.Add(((ArqItem)o).Caminho);
                int feitas = 0; List<string> avisos = new List<string>();
                try
                {
                    if (sep)
                    {
                        foreach (string a in arqs)
                        {
                            string nome = Path.GetFileNameWithoutExtension(a), av;
                            bool anexar = false;
                            if (PecaEquipe.Existe(pastaEq, tipo, nome))
                            {
                                if (Tema.Msg("Já existe a peça '" + nome + "' nesse tipo.\r\n\r\nColocar o arquivo '" + Path.GetFileName(a) + "' nela? (se ela já tiver um arquivo com esse nome, ele é substituído)", titulo, MessageBoxButtons.YesNo, MessageBoxIcon.Question) != DialogResult.Yes) { avisos.Add(nome + " (já existia)"); continue; }
                                anexar = true;
                            }
                            PecaEquipe.Criar(pastaEq, nome, "", cmbFab.Text.Trim(), cmbGrupo.Text.Trim(), tipo, txtLink.Text.Trim(), "", new string[] { a }, anexar, anexar, out av);
                            if (av != "") avisos.Add(av);
                            feitas++;
                        }
                    }
                    else
                    {
                        string nome = txtNome.Text.Trim(), av; bool anexar = false;
                        if (PecaEquipe.Existe(pastaEq, tipo, nome))
                        {
                            if (Tema.Msg("Já existe a peça '" + nome + "' nesse tipo.\r\n\r\nAdicionar esses arquivos a ela? (arquivos com o mesmo nome serão substituídos)\r\n\r\nO código, a foto, o link e os outros dados dela continuam como estão; para mudar, use \"editar\" no catálogo." + (ed.Ligado ? " Se ela for uma montagem, os arquivos entram como partes dela." : ""), titulo, MessageBoxButtons.YesNo, MessageBoxIcon.Question) != DialogResult.Yes) return;
                            anexar = true;
                        }
                        PecaEquipe.Criar(pastaEq, nome, txtCod.Text.Trim(), cmbFab.Text.Trim(), cmbGrupo.Text.Trim(), tipo, txtLink.Text.Trim(), txtFoto.Text, arqs.ToArray(), anexar, anexar, ed.Partes(), out av);
                        if (av != "") avisos.Add(av);
                        feitas = 1;
                    }
                }
                catch (Exception ex) { Tema.Msg("Não consegui adicionar: " + ex.Message, titulo, MessageBoxButtons.OK, MessageBoxIcon.Warning); return; }
                Listas.Extras();
                string msg = feitas + " peça(s) adicionada(s) em:\r\n" + Path.Combine(Path.Combine(pastaEq, "Pecas"), tipo) + "\r\n\r\nO catálogo se atualiza sozinho ao voltar para ele (ou aperte F5). O Google Drive envia para a equipe em alguns instantes.";
                if (avisos.Count > 0) msg += "\r\n\r\n" + string.Join("\r\n", avisos.ToArray());
                Tema.Msg(msg, titulo, MessageBoxButtons.OK, MessageBoxIcon.Information);
                f.Close();
            };
            f.ShowDialog();
        }
    }

    // ------------------------------------------------------------------ editar peca da equipe
    static class Editar
    {
        public static void Rodar(string arquivo)
        {
            string titulo = "Editar peça - FTC_CAD";
            string pasta = Cfg.PastaEquipe();
            if (pasta == null) { Tema.Msg("A pasta da equipe não está configurada.", titulo, MessageBoxButtons.OK, MessageBoxIcon.Warning); return; }
            PecaEquipe p;
            try { p = PecaEquipe.Abrir(pasta, arquivo); }
            catch (Exception ex) { Tema.Msg(ex.Message, titulo, MessageBoxButtons.OK, MessageBoxIcon.Warning); return; }
            Dictionary<string, object> m = p.Meta;
            string foto = Json.Str(m, "foto");

            Form f = Tema.Janela(titulo, 560, 650);
            Tema.Rotulo(f, "Arquivos da peça", 20, 12, 520, 20);
            ListBox lst = Tema.Lista(f, 20, 34, 400, 88);
            Button btnArq = Tema.Botao_(f, "Adicionar...", 430, 34, 110, 28, false);
            Button btnTirar = Tema.Botao_(f, "Tirar", 430, 68, 110, 28, true);
            Label ldica = Tema.Rotulo(f, "Os arquivos tirados vão para a Lixeira ao salvar.", 20, 126, 520, 20); ldica.ForeColor = Tema.Suave;
            EditorPartes ed = new EditorPartes(f, lst, 150, p.Montagem, p.Montagem ? p.Partes() : null);
            Tema.Rotulo(f, "Nome da peça", 20, 210, 520, 20);
            TextBox txtNome = Tema.Caixa(f, 20, 232, 520);
            Tema.Rotulo(f, "Código (opcional, ex.: 2101-0006-0001)", 20, 268, 520, 20);
            TextBox txtCod = Tema.Caixa(f, 20, 290, 520);
            Tema.Rotulo(f, "Fabricante", 20, 326, 250, 20);
            ComboBox cmbFab = Tema.Combo(f, 20, 348, 250, true); cmbFab.Items.AddRange(new object[] { "goBILDA", "REV", "AndyMark", "Outro" });
            Tema.Rotulo(f, "Tipo de peça", 290, 326, 250, 20);
            ComboBox cmbTipo = Tema.Combo(f, 290, 348, 250, false); cmbTipo.Items.AddRange(Adicionar.Tipos);
            Tema.Rotulo(f, "Grupo (opcional): aparece junto dos fabricantes e como etiqueta", 20, 384, 520, 20);
            ComboBox cmbGrupo = Tema.Combo(f, 20, 406, 520, true);
            try { foreach (string g in Listas.Grupos(pasta)) cmbGrupo.Items.Add(g); } catch { }
            Tema.Rotulo(f, "Link da página do produto (opcional)", 20, 442, 520, 20);
            TextBox txtLink = Tema.Caixa(f, 20, 464, 520);
            Tema.Rotulo(f, "Foto da peça (.jpg ou .png)", 20, 500, 520, 20);
            TextBox txtFoto = Tema.Caixa(f, 20, 522, 290); txtFoto.ReadOnly = true;
            Button btnFoto = Tema.Botao_(f, "Trocar...", 320, 521, 100, 28, false);
            Button btnTirarFoto = Tema.Botao_(f, "Tirar foto", 430, 521, 110, 28, true);
            Label dica = Tema.Rotulo(f, "Se mudar o tipo, a pasta da peça vai para o novo tipo.", 20, 556, 520, 20); dica.ForeColor = Tema.Suave;
            Label lp = Tema.Rotulo(f, "Pasta da equipe: " + pasta, 20, 578, 520, 20); lp.ForeColor = Tema.Suave;
            Button ok = Tema.Botao_(f, "Salvar", 300, 610, 120, 30, false);
            Button cancel = Tema.Botao_(f, "Cancelar", 430, 610, 110, 30, true);
            cancel.Click += delegate { f.Close(); };

            foreach (string a in p.Arquivos()) lst.Items.Add(new ArqItem(a, false));
            ed.Novos(p.Arquivos());     // peca que ainda nao e montagem, mas o STEP dela tem varias partes: ja abre com "Montagem" ligado
            ed.Atualizar();
            txtNome.Text = p.Nome; txtCod.Text = p.Codigo;
            cmbFab.Text = Json.Str(m, "fab") != "" ? Json.Str(m, "fab") : "Outro";
            string tipoIni = p.Tipo;
            if (!cmbTipo.Items.Contains(tipoIni)) cmbTipo.Items.Add(tipoIni);
            cmbTipo.SelectedItem = tipoIni;
            cmbGrupo.Text = Json.Str(m, "grupo"); txtLink.Text = Json.Str(m, "link");
            txtFoto.Text = foto != "" ? foto : "(sem foto)";
            string fotoNova = null; bool tirarFoto = false;
            List<string> remover = new List<string>();      // nomes de arquivos atuais que o usuario tirou da lista
            btnArq.Click += delegate
            {
                using (OpenFileDialog d = new OpenFileDialog())
                {
                    d.Filter = FiltrosArquivo.Todos; d.Multiselect = true;
                    if (d.ShowDialog() != DialogResult.OK) return;
                    foreach (string a in d.FileNames)
                    {
                        ArqItem igual = null; foreach (object o in lst.Items) if (string.Equals(((ArqItem)o).Nome, Path.GetFileName(a), StringComparison.OrdinalIgnoreCase)) igual = (ArqItem)o;
                        if (igual != null)
                        {
                            if (string.Equals(Path.GetFullPath(a), Path.GetFullPath(igual.Caminho), StringComparison.OrdinalIgnoreCase)) continue;   // escolheu o proprio arquivo da peca
                            if (Tema.Msg("A peça já tem o arquivo '" + igual.Nome + "'. Substituir?", titulo, MessageBoxButtons.YesNo, MessageBoxIcon.Question) != DialogResult.Yes) continue;
                            if (!igual.Novo && !remover.Contains(igual.Nome)) remover.Add(igual.Nome);   // o antigo vai para a Lixeira ao salvar (e sai mesmo se o novo for tirado depois)
                            lst.Items.Remove(igual);
                        }
                        lst.Items.Add(new ArqItem(a, true));      // arquivo trocado (mesmo nome) continua com as mesmas partes
                    }
                    ed.Novos(d.FileNames); ed.Atualizar();
                }
            };
            btnTirar.Click += delegate
            {
                for (int i = lst.SelectedIndices.Count - 1; i >= 0; i--)
                {
                    ArqItem it = (ArqItem)lst.Items[lst.SelectedIndices[i]];
                    if (!it.Novo) remover.Add(it.Nome);
                    lst.Items.RemoveAt(lst.SelectedIndices[i]);
                }
                ed.Atualizar();
            };
            btnFoto.Click += delegate
            {
                using (OpenFileDialog d = new OpenFileDialog())
                {
                    d.Filter = "Imagens (*.jpg;*.jpeg;*.png)|*.jpg;*.jpeg;*.png";
                    if (d.ShowDialog() == DialogResult.OK) { fotoNova = d.FileName; tirarFoto = false; txtFoto.Text = d.FileName; }
                }
            };
            btnTirarFoto.Click += delegate { fotoNova = null; tirarFoto = true; txtFoto.Text = "(sem foto)"; };
            ok.Click += delegate
            {
                if (txtNome.Text.Trim() == "") { Tema.Msg("Digite o nome da peça.", titulo, MessageBoxButtons.OK, MessageBoxIcon.Warning); return; }
                if (lst.Items.Count == 0) { Tema.Msg("A peça precisa ter pelo menos um arquivo.", titulo, MessageBoxButtons.OK, MessageBoxIcon.Warning); return; }
                try
                {
                    string aviso; List<string> novos = new List<string>();
                    foreach (object o in lst.Items) if (((ArqItem)o).Novo) novos.Add(((ArqItem)o).Caminho);
                    p.Aplicar(txtNome.Text.Trim(), txtCod.Text.Trim(), cmbFab.Text.Trim(), cmbGrupo.Text.Trim(), Convert.ToString(cmbTipo.SelectedItem), txtLink.Text.Trim(), fotoNova, tirarFoto, novos.ToArray(), remover.ToArray(), ed.Partes(), out aviso);
                    Listas.Extras(); try { Listas.Estoque(); } catch { }
                    string msg = "Peça atualizada. O catálogo se atualiza sozinho ao voltar para ele (ou aperte F5). O Google Drive envia para a equipe em alguns instantes.";
                    if (aviso != "") msg += "\r\n\r\n" + aviso;
                    Tema.Msg(msg, titulo, MessageBoxButtons.OK, MessageBoxIcon.Information);
                    f.Close();
                }
                catch (Exception ex) { Tema.Msg("Não consegui salvar: " + ex.Message, titulo, MessageBoxButtons.OK, MessageBoxIcon.Warning); }
            };
            f.ShowDialog();
        }
    }

    // ------------------------------------------------------------------ STL de uma parte de montagem da equipe (clique no catalogo)
    // Converte so aquela parte, direto do STEP da pasta da equipe, com o conversor step2stl (OpenCascade), baixado na primeira vez.
    // O STL fica no computador (pasta STL ao lado do programa), nunca no Drive; e reaproveitado enquanto o STEP nao mudar.
    static class GerarStl
    {
        public const string Conversor = "step2stl-1.exe";       // versao no nome: conversor novo = nome novo (o antigo nao e reaproveitado)
        public static string PastaConv { get { return Path.Combine(Program.Root, "ferramentas"); } }
        public static string PastaStl { get { return Path.Combine(Program.Root, "STL"); } }

        // destino do STL de uma parte (sem gerar)
        public static string Destino(PecaEquipe p, Parte parte, List<Parte> todas)
        {
            int iguais = 0; foreach (Parte x in todas) if (x.Junto == "" && string.Equals(PecaEquipe.NomeSeguro(x.Nome), PecaEquipe.NomeSeguro(parte.Nome), StringComparison.OrdinalIgnoreCase)) iguais++;
            string n = PecaEquipe.NomeSeguro(parte.Nome);
            if (iguais > 1) n += " (" + (parte.Pd != "" ? parte.Pd.TrimStart('#') : PecaEquipe.NomeSeguro(Path.GetFileNameWithoutExtension(parte.Arq))) + ")";
            return Path.Combine(Path.Combine(PastaStl, PecaEquipe.NomeSeguro(p.Nome)), n + ".stl");
        }
        public static bool Atual(string stl, string step)
        {
            try { return File.Exists(stl) && new FileInfo(stl).Length > 84 && File.GetLastWriteTimeUtc(stl) >= File.GetLastWriteTimeUtc(step); } catch { return false; }
        }
        static bool ConversorOk(string exe)
        {
            try
            {
                if (!File.Exists(exe) || new FileInfo(exe).Length < 1000000) return false;
                using (FileStream fs = File.OpenRead(exe)) return fs.ReadByte() == 'M' && fs.ReadByte() == 'Z';
            }
            catch { return false; }
        }

        public static void Rodar(string arquivo, string arq, string pd)
        {
            string titulo = "STL da parte - FTC_CAD";
            string pasta = Cfg.PastaEquipe();
            if (pasta == null) { Tema.Msg("A pasta da equipe não está configurada.", titulo, MessageBoxButtons.OK, MessageBoxIcon.Warning); return; }
            if (pd != "-" && !Regex.IsMatch(pd ?? "", @"^#\d+$")) return;
            PecaEquipe p; string step = null;
            try { p = PecaEquipe.Abrir(pasta, arquivo); }
            catch (Exception ex) { Tema.Msg(ex.Message, titulo, MessageBoxButtons.OK, MessageBoxIcon.Warning); return; }
            foreach (string a in p.Arquivos()) if (string.Equals(Path.GetFileName(a), arq, StringComparison.OrdinalIgnoreCase)) step = a;
            if (step == null || !StepLeitor.EhStep(step)) { Tema.Msg("Não achei o arquivo STEP '" + arq + "' nessa peça. O catálogo pode estar desatualizado: aperte F5.", titulo, MessageBoxButtons.OK, MessageBoxIcon.Warning); return; }
            List<Parte> todas = p.Partes();
            Parte parte = todas.Find(delegate(Parte x) { return string.Equals(x.Arq, arq, StringComparison.OrdinalIgnoreCase) && (pd == "-" ? x.Pd == "" : x.Pd == pd); });
            if (parte == null) { parte = new Parte(arq, "", 1); parte.Pd = pd == "-" ? "" : pd; }
            string destino = Destino(p, parte, todas);
            string exe = Path.Combine(PastaConv, Conversor);

            JanelaProgresso f = new JanelaProgresso(titulo, parte.Nome, 520);
            bool ok = false; string erro = null;
            f.Shown += delegate
            {
                Thread th = new Thread(delegate()
                {
                    string tmpExe = exe + ".baixando", tmpStl = destino + ".gerando";
                    try
                    {
                        if (Atual(destino, step)) ok = true;
                        else
                        {
                            if (!ConversorOk(exe))
                            {
                                f.Ui(delegate { f.LDetalhe.Text = "Primeira vez: baixando o conversor de STL (só uma vez)."; });
                                Directory.CreateDirectory(PastaConv);
                                if (!Rede.Baixar(Program.Base + "ferramentas/" + Conversor, tmpExe, delegate(long l, long t) { f.Progresso(l, t); return f.Cancelar; })) return;
                                if (File.Exists(exe)) File.Delete(exe);
                                File.Move(tmpExe, exe);
                                if (!ConversorOk(exe)) { try { File.Delete(exe); } catch { } throw new Exception("o conversor baixado veio inválido."); }
                            }
                            f.Ui(delegate { f.Barra.Style = ProgressBarStyle.Marquee; f.LStatus.Text = "Convertendo para STL..."; f.LDetalhe.Text = "Lendo " + Path.GetFileName(step) + " (um STEP grande pode demorar)"; });
                            Directory.CreateDirectory(Path.GetDirectoryName(destino));
                            ProcessStartInfo si = new ProcessStartInfo(exe, "\"" + step + "\" \"" + (parte.Pd != "" ? parte.Pd : "-") + "\" \"" + tmpStl + "\"");
                            si.UseShellExecute = false; si.CreateNoWindow = true; si.WorkingDirectory = PastaConv;
                            using (Process pr = Process.Start(si))
                            {
                                while (!pr.WaitForExit(200)) if (f.Cancelar) { try { pr.Kill(); } catch { } return; }
                                int c = pr.ExitCode;
                                if (c == 2) throw new Exception("não consegui ler o arquivo STEP.");
                                if (c == 3) throw new Exception("essa parte não existe mais no STEP (o arquivo foi trocado?). Abra \"editar\" na peça e salve para atualizar as partes.");
                                if (c == 4) throw new Exception("essa parte não tem forma 3D no STEP.");
                                if (c != 0 || !File.Exists(tmpStl) || new FileInfo(tmpStl).Length <= 84) throw new Exception("o conversor não conseguiu gerar o STL (código " + c + ").");
                            }
                            if (File.Exists(destino)) File.Delete(destino);
                            File.Move(tmpStl, destino); ok = true;
                        }
                    }
                    catch (Exception ex) { erro = ex.Message; }
                    finally
                    {
                        try { if (File.Exists(tmpExe)) File.Delete(tmpExe); } catch { }
                        try { if (File.Exists(tmpStl)) File.Delete(tmpStl); } catch { }
                    }
                    f.Ui(delegate
                    {
                        if (!ok) { f.Close(); return; }
                        try { Clipboard.SetText(destino); } catch { }
                        f.Barra.Style = ProgressBarStyle.Blocks; f.Barra.Value = 1000;
                        f.LStatus.Text = "Pronto! O caminho do STL foi copiado."; f.LDetalhe.Text = destino;
                        f.Cancelar = false; f.Btn.Enabled = true; f.Btn.Text = "Fechar";
                        System.Windows.Forms.Timer tm = new System.Windows.Forms.Timer(); tm.Interval = 1800;
                        tm.Tick += delegate { tm.Stop(); f.Close(); }; tm.Start();
                    });
                });
                th.IsBackground = true; th.Start();
            };
            f.ShowDialog();
            if (!ok && erro != null) Tema.Msg("Não consegui gerar o STL: " + erro, titulo, MessageBoxButtons.OK, MessageBoxIcon.Error);
        }
    }

    // ------------------------------------------------------------------ modo teste (so neste computador)
    // O app passa a se atualizar por um branch do GitHub (versao em teste) em vez da main. A equipe nao e afetada.
    static class ModoTeste
    {
        public static bool Valido(string r) { return r != null && Regex.IsMatch(r, @"^[A-Za-z0-9._/-]{1,100}$") && !r.Contains("..") && !r.StartsWith("/") && !r.EndsWith("/"); }
        // teste.js: o catalogo mostra a aba "Teste" (so com o app que entende ftccad://teste) e o selo quando esta em teste
        public static void Js()
        {
            Dictionary<string, object> d = new Dictionary<string, object>();
            d["ramo"] = Program.Ramo; d["ver"] = Program.Ramo == "main" ? "" : Cfg.Get("testeVer");
            File.WriteAllText(Path.Combine(Program.Root, "teste.js"), "window.TESTE = " + Json.S().Serialize(d) + ";", new UTF8Encoding(false));
        }
        public static void Trocar(string ramo)
        {
            string titulo = "Modo teste - FTC_CAD";
            if (!Valido(ramo)) { Tema.Msg("Nome de versão inválido: " + ramo, titulo, MessageBoxButtons.OK, MessageBoxIcon.Warning); return; }
            bool teste = ramo != "main";
            string remoto = null, erro = null;
            Form splash = Abrir.Splash(teste ? "Buscando a versão de teste '" + ramo + "'..." : "Voltando para a versão publicada...");
            Task t = Task.Factory.StartNew(delegate()
            {
                try
                {
                    if (teste) { remoto = Rede.Sha(ramo, 15000); Program.Ref = remoto; }
                    else remoto = Rede.Texto("versao.txt", 15000).Trim();
                }
                catch (Exception ex) { erro = ex.Message; }
            });
            while (!t.IsCompleted) { Application.DoEvents(); Thread.Sleep(30); }
            if (remoto == null)
            {
                splash.Close();
                Tema.Msg(teste ? "Não achei a versão de teste '" + ramo + "' no GitHub (" + erro + "). Nada foi mudado." : "Sem conexão com o GitHub (" + erro + "). Nada foi mudado.", titulo, MessageBoxButtons.OK, MessageBoxIcon.Warning);
                return;
            }
            string ramoAntes = Cfg.Get("ramo"), verAntes = Cfg.Get("testeVer");
            Cfg.Set("ramo", ramo); Cfg.Set("testeVer", "");
            t = Task.Factory.StartNew(delegate() { try { Abrir.Atualizar(remoto); } catch (Exception ex) { erro = ex.Message; } });
            while (!t.IsCompleted) { Application.DoEvents(); Thread.Sleep(30); }
            splash.Close();
            if (erro != null)
            {
                Cfg.Set("ramo", ramoAntes); Cfg.Set("testeVer", verAntes);
                try { File.Delete(Program.Exe + ".novo"); } catch { }
                Tema.Msg("Não consegui baixar a versão (" + erro + "). Continua a de antes.", titulo, MessageBoxButtons.OK, MessageBoxIcon.Warning);
                return;
            }
            // versao.txt vazio: se a versao de teste for de antes do modo teste (nao sabe dele), ela volta sozinha para a publicada na abertura seguinte
            if (teste) { try { File.WriteAllText(Path.Combine(Program.Root, "versao.txt"), ""); } catch { } }
            try { ModoTeste.Js(); Listas.Extras(); } catch { }
            Tema.Msg((teste ? "Modo teste ligado: versão '" + ramo + "'." : "Modo teste desligado: voltou para a versão publicada.") + "\r\n\r\nFeche a janela do catálogo e abra o FTC_CAD de novo para usar essa versão.", titulo, MessageBoxButtons.OK, MessageBoxIcon.Information);
        }
    }

    // abre o Explorer na pasta da peca da equipe (so a pasta: nunca abre os arquivos, que podem ser qualquer coisa)
    static class PastaPeca
    {
        public static void Abrir(string arquivo)
        {
            string pasta = Cfg.PastaEquipe();
            if (pasta == null) return;
            try
            {
                PecaEquipe p = PecaEquipe.Abrir(pasta, arquivo);
                if (p.Legado) Process.Start("explorer.exe", "/select,\"" + p.Step + "\""); else Process.Start("explorer.exe", "\"" + p.Dir + "\"");
            }
            catch (Exception ex) { Tema.Msg(ex.Message, "Abrir pasta - FTC_CAD", MessageBoxButtons.OK, MessageBoxIcon.Warning); }
        }
    }

    // ------------------------------------------------------------------ estoque da equipe (pecas disponiveis, com quantidade opcional)
    // estoque.json na pasta compartilhada: { "<pasta/nome da peca em minusculas>": { "q": quantidade (opcional) } }
    // ------------------------------------------------------------------ trocar a pasta da equipe (ftccad://pasta)
    // A pessoa escolhe a pasta nova (nada pre-configurado). Se a antiga tem pecas, oferece mover: a pasta Pecas (pecas, arquivos, fotos)
    // e o estoque.json. Cada item e copiado e conferido (tamanho de cada arquivo) e so entao o original vai para a Lixeira (nunca apaga
    // de vez). O que ja existe com o mesmo nome na pasta nova fica como esta e o original continua na antiga. Outros arquivos da pasta
    // antiga (que nao sao do app) nao sao mexidos.
    static class TrocarPasta
    {
        public class Resultado { public int Pecas; public List<string> Ficaram = new List<string>(); public List<string> Duplicadas = new List<string>(); }

        public static void Rodar()
        {
            string titulo = "Pasta da equipe - FTC_CAD";
            string atual = Cfg.Get("pastaEquipe");
            string nova = Cfg.EscolherPasta(titulo, atual);
            if (nova == null) return;
            if (atual != "" && Igual(atual, nova)) { Tema.Msg("Essa já é a pasta da equipe.", titulo, MessageBoxButtons.OK, MessageBoxIcon.Information); return; }
            Resultado r = null;
            if (atual != "" && TemPecas(atual))
            {
                string pa = Path.GetFullPath(Path.Combine(atual, "Pecas")).TrimEnd('\\', '/');
                if (Igual(pa, nova) || Path.GetFullPath(nova).StartsWith(pa + Path.DirectorySeparatorChar, StringComparison.OrdinalIgnoreCase))
                { Tema.Msg("A pasta nova não pode ficar dentro da pasta Pecas da pasta atual.", titulo, MessageBoxButtons.OK, MessageBoxIcon.Warning); return; }
                DialogResult q = Tema.Msg("Mover as peças da equipe para a pasta nova?\r\n\r\nDe: " + atual + "\r\nPara: " + nova +
                    "\r\n\r\nVão a pasta Pecas (peças, arquivos e fotos) e o estoque.json. Cada arquivo é copiado e conferido antes de o original ir para a Lixeira. Os outros arquivos da pasta atual não são mexidos." +
                    "\r\n\r\nSim: mover as peças e passar a usar a pasta nova\r\nNão: só passar a usar a pasta nova (as peças continuam na atual)", titulo, MessageBoxButtons.YesNoCancel, MessageBoxIcon.Question);
                if (q == DialogResult.Cancel) return;
                if (q == DialogResult.Yes) { r = MoverComJanela(atual, nova, titulo); if (r == null) return; }
            }
            Cfg.Set("pastaEquipe", nova);
            try { Listas.Extras(); } catch { }
            try { Listas.Estoque(); } catch { }
            string m = "Pronto! A pasta da equipe agora é:\r\n" + nova;
            if (r != null)
            {
                m += "\r\n\r\n" + (r.Pecas == 1 ? "1 peça movida." : r.Pecas + " peças movidas.");
                if (r.Ficaram.Count > 0) m += "\r\n\r\nFicaram na pasta antiga (" + atual + "):\r\n" + Lista(r.Ficaram);
                if (r.Duplicadas.Count > 0) m += "\r\n\r\nForam copiadas, mas o original não foi para a Lixeira (aberto em outro programa?) e continua também na pasta antiga:\r\n" + Lista(r.Duplicadas);
            }
            m += "\r\n\r\nVolte para o catálogo para ver as peças da pasta nova.";
            Tema.Msg(m, titulo, MessageBoxButtons.OK, (r != null && (r.Ficaram.Count > 0 || r.Duplicadas.Count > 0)) ? MessageBoxIcon.Warning : MessageBoxIcon.Information);
        }
        static string Lista(List<string> l)
        {
            StringBuilder sb = new StringBuilder();
            for (int i = 0; i < l.Count && i < 15; i++) sb.Append("• ").Append(l[i]).Append("\r\n");
            if (l.Count > 15) sb.Append("... e mais ").Append(l.Count - 15).Append("\r\n");
            return sb.ToString().TrimEnd();
        }
        static bool Igual(string a, string b) { try { return string.Equals(Path.GetFullPath(a).TrimEnd('\\', '/'), Path.GetFullPath(b).TrimEnd('\\', '/'), StringComparison.OrdinalIgnoreCase); } catch { return false; } }
        public static bool TemPecas(string pasta)
        {
            string pa = Path.Combine(pasta, "Pecas");
            return (Directory.Exists(pa) && Directory.GetFileSystemEntries(pa).Length > 0) || File.Exists(Path.Combine(pasta, "estoque.json"));
        }

        static Resultado MoverComJanela(string de, string para, string titulo)
        {
            JanelaProgresso f = new JanelaProgresso(titulo, "Movendo as peças da equipe", 560);
            f.Btn.Visible = false; bool rodando = true;
            f.FormClosing += delegate(object o, FormClosingEventArgs e) { if (rodando) e.Cancel = true; };   // no meio da copia nao fecha
            Resultado r = null; string erro = null;
            f.Shown += delegate
            {
                Thread th = new Thread(delegate()
                {
                    try
                    {
                        r = Mover(de, para, delegate(long feito, long total, string item)
                        {
                            f.Ui(delegate
                            {
                                f.Barra.Value = total > 0 ? (int)Math.Min(1000, 1000 * feito / total) : 0;
                                f.LStatus.Text = string.Format("Copiando e conferindo... {0:0.0} de {1:0.0} MB", feito / 1048576.0, total / 1048576.0);
                                f.LDetalhe.Text = item;
                            });
                        });
                    }
                    catch (Exception ex) { erro = ex.Message; }
                    f.Ui(delegate { rodando = false; f.Close(); });
                });
                th.IsBackground = true; th.Start();
            };
            f.ShowDialog();
            if (erro != null) { Tema.Msg("Não consegui mover as peças: " + erro + "\r\n\r\nA pasta da equipe não foi trocada.", titulo, MessageBoxButtons.OK, MessageBoxIcon.Error); return null; }
            return r;
        }

        // move Pecas\ e estoque.json de "de" para "para". prog(bytes feitos, bytes no total, item atual)
        public static Resultado Mover(string de, string para, Action<long, long, string> prog)
        {
            Resultado r = new Resultado();
            string pa = Path.GetFullPath(Path.Combine(de, "Pecas")).TrimEnd('\\', '/'), pn = Path.Combine(para, "Pecas");
            // itens: cada peca (pasta Pecas\<Tipo>\<Nome>, ou arquivo do formato antigo), cada foto de _fotos, e arquivos soltos
            List<string> itens = new List<string>();
            if (Directory.Exists(pa))
            {
                foreach (string x in Directory.GetFiles(pa)) itens.Add(x);
                foreach (string d in Directory.GetDirectories(pa)) itens.AddRange(Directory.GetFileSystemEntries(d));
            }
            long total = 0, feito = 0; foreach (string x in itens) total += Tamanho(x);
            Directory.CreateDirectory(pn);
            foreach (string x in itens)
            {
                string rel = x.Substring(pa.Length + 1), dest = Path.Combine(pn, rel);
                long tam = Tamanho(x);
                if (prog != null) prog(feito, total, rel);
                string pai = Path.GetFileName(Path.GetDirectoryName(x)) ?? "";
                bool foto = string.Equals(pai, "_fotos", StringComparison.OrdinalIgnoreCase);
                bool peca = !foto && (Directory.Exists(x) || x.EndsWith(".json", StringComparison.OrdinalIgnoreCase));
                bool criou = false;
                try
                {
                    if (File.Exists(dest) || Directory.Exists(dest))
                    {
                        if (File.Exists(x) && File.Exists(dest) && MesmoArquivo(x, dest)) { if (peca) r.Pecas++; ParaLixeira(x, rel, r); }      // ja esta la igual
                        else r.Ficaram.Add(rel + " (já existe uma com esse nome na pasta nova)");
                    }
                    else
                    {
                        criou = true; Copiar(x, dest);
                        if (!Confere(x, dest)) { Desfazer(dest); r.Ficaram.Add(rel + " (a cópia não conferiu)"); }
                        else { if (peca) r.Pecas++; ParaLixeira(x, rel, r); }
                    }
                }
                catch (Exception ex) { if (criou) Desfazer(dest); r.Ficaram.Add(rel + " (" + ex.Message + ")"); }
                feito += tam;
            }
            // pastas que ficaram vazias (so as vazias: nao tem nada nelas)
            if (Directory.Exists(pa))
            {
                foreach (string d in Directory.GetDirectories(pa)) try { if (Directory.GetFileSystemEntries(d).Length == 0) Directory.Delete(d); } catch { }
                try { if (Directory.GetFileSystemEntries(pa).Length == 0) Directory.Delete(pa); } catch { }
            }
            // estoque: se a pasta nova ja tem um, junta (o da pasta nova vale quando a mesma peca esta nos dois)
            string ea = Path.Combine(de, "estoque.json"), en = Path.Combine(para, "estoque.json");
            if (File.Exists(ea))
            {
                try
                {
                    Dictionary<string, object> a = EstoqueEquipe.Ler(de);
                    Dictionary<string, object> n = EstoqueEquipe.Ler(para);
                    foreach (KeyValuePair<string, object> kv in a) if (!n.ContainsKey(kv.Key)) n[kv.Key] = kv.Value;
                    EstoqueEquipe.Gravar(para, n);
                    ParaLixeira(ea, "estoque.json", r);
                    string ba = ea + ".bak"; if (File.Exists(ba)) ParaLixeira(ba, "estoque.json.bak", r);
                }
                catch (Exception ex) { r.Ficaram.Add("estoque.json (" + ex.Message + ")"); }
            }
            return r;
        }
        static void ParaLixeira(string x, string rel, Resultado r) { try { PecaEquipe.Lixeira(x); } catch { r.Duplicadas.Add(rel); } }
        static long Tamanho(string x)
        {
            if (File.Exists(x)) return new FileInfo(x).Length;
            long t = 0; if (Directory.Exists(x)) foreach (string f in Directory.GetFiles(x, "*", SearchOption.AllDirectories)) t += new FileInfo(f).Length;
            return t;
        }
        static void Copiar(string x, string dest)
        {
            if (File.Exists(x)) { Directory.CreateDirectory(Path.GetDirectoryName(dest)); File.Copy(x, dest, false); return; }
            Directory.CreateDirectory(dest);
            foreach (string f in Directory.GetFiles(x)) File.Copy(f, Path.Combine(dest, Path.GetFileName(f)), false);
            foreach (string d in Directory.GetDirectories(x)) Copiar(d, Path.Combine(dest, Path.GetFileName(d)));
        }
        // a copia tem os mesmos arquivos com o mesmo tamanho
        static bool Confere(string x, string dest)
        {
            if (File.Exists(x)) return File.Exists(dest) && new FileInfo(x).Length == new FileInfo(dest).Length;
            if (!Directory.Exists(dest)) return false;
            foreach (string f in Directory.GetFiles(x)) if (!Confere(f, Path.Combine(dest, Path.GetFileName(f)))) return false;
            foreach (string d in Directory.GetDirectories(x)) if (!Confere(d, Path.Combine(dest, Path.GetFileName(d)))) return false;
            return true;
        }
        // tira so a copia que este app acabou de criar (o original continua na pasta antiga)
        static void Desfazer(string dest) { try { if (Directory.Exists(dest)) Directory.Delete(dest, true); else if (File.Exists(dest)) File.Delete(dest); } catch { } }
        static bool MesmoArquivo(string a, string b)
        {
            if (new FileInfo(a).Length != new FileInfo(b).Length) return false;
            using (FileStream fa = File.OpenRead(a)) using (FileStream fb = File.OpenRead(b))
            {
                byte[] ba = new byte[1 << 16], bb = new byte[1 << 16]; int n;
                while ((n = fa.Read(ba, 0, ba.Length)) > 0)
                {
                    int m = 0; while (m < n) { int k = fb.Read(bb, m, n - m); if (k <= 0) return false; m += k; }
                    for (int i = 0; i < n; i++) if (ba[i] != bb[i]) return false;
                }
            }
            return true;
        }
    }

    static class EstoqueEquipe
    {
        static string Arq(string pasta) { return Path.Combine(pasta, "estoque.json"); }

        // le o estoque; lanca excecao se o arquivo existe mas nao da para ler (para nunca apagar o estoque da equipe por engano)
        public static Dictionary<string, object> Ler(string pasta)
        {
            string p = Arq(pasta);
            if (!File.Exists(p)) return new Dictionary<string, object>();
            string txt = File.ReadAllText(p, Encoding.UTF8);
            if (txt.Trim() == "") return new Dictionary<string, object>();
            return Json.S().Deserialize<Dictionary<string, object>>(txt);
        }

        public static void Definir(string chave, bool tem, int qtd)
        {
            string titulo = "Estoque - FTC_CAD";
            string pasta = Cfg.PastaEquipe();
            if (pasta == null) pasta = Cfg.PedirPastaEquipe(titulo);
            if (pasta == null) return;
            Dictionary<string, object> d;
            try { d = Ler(pasta); }       // le de novo na hora: outros PCs podem ter mudado
            catch (Exception ex)
            {
                Tema.Msg("Não consegui ler o estoque.json da pasta da equipe (" + ex.Message + ").\r\n\r\nNada foi alterado. Espere o Google Drive terminar de sincronizar e tente de novo.", titulo, MessageBoxButtons.OK, MessageBoxIcon.Warning);
                return;
            }
            chave = chave.Replace('\\', '/').ToLowerInvariant();
            if (!tem) d.Remove(chave);
            else
            {
                Dictionary<string, object> e = new Dictionary<string, object>();
                if (qtd > 0) e["q"] = qtd;
                d[chave] = e;
            }
            Gravar(pasta, d);
            Listas.Estoque();
        }

        public static void Gravar(string pasta, Dictionary<string, object> d)
        {
            string alvo = Arq(pasta), tmp = alvo + ".tmp";
            File.WriteAllText(tmp, Json.S().Serialize(d), new UTF8Encoding(false));
            if (File.Exists(alvo)) File.Replace(tmp, alvo, alvo + ".bak"); else File.Move(tmp, alvo);
        }

        // chave de uma peca da equipe no estoque: igual a do catalogo (pasta/nome do cartao, minusculas, sem .step)
        public static string Chave(string tipo, string nome, string codigo, string step)
        {
            if (tipo == "") tipo = "Outros";
            string n = nome; if (n == "") n = Path.GetFileNameWithoutExtension(step);
            if (codigo != "") n = codigo + " - " + n;
            return Regex.Replace(("Equipe/" + tipo + "/" + n).ToLowerInvariant(), @"\.(step|stp)$", "");
        }

        // leva a marcacao de estoque de uma peca para a chave nova (quando ela e renomeada ou muda de tipo)
        public static void Mover(string pasta, string de, string para)
        {
            if (de == para) return;
            Dictionary<string, object> d = Ler(pasta);
            object v; if (!d.TryGetValue(de, out v)) return;
            d.Remove(de); d[para] = v;
            Gravar(pasta, d);
        }
    }

    // ------------------------------------------------------------------ instalacao (primeira abertura)
    static class Instalacao
    {
        // devolve true se instalou (ou ja estava instalado), false se cancelou
        public static bool Rodar()
        {
            List<Item> todos = Manifesto.Ler();
            List<Item> faltam = new List<Item>(); long bytes = 0;
            foreach (Item it in todos)
            {
                if (Manifesto.Tudo_Pular(it) || it.S > 20L * 1048576) continue;
                string d = Manifesto.Destino(it);
                if (File.Exists(d) && new FileInfo(d).Length > 0) continue;
                faltam.Add(it); bytes += it.S;
            }
            Form f = Tema.Janela("Instalador FTC_CAD", 560, 300);
            Label t = Tema.Rotulo(f, "Biblioteca de modelos STEP - FTC", 20, 14, 520, 30); t.Font = new Font("Segoe UI Semibold", 13F); t.ForeColor = Tema.Titulo;
            Label st = Tema.Rotulo(f, "Como você quer instalar?", 20, 52, 520, 24);
            RadioButton r1 = new RadioButton(); r1.Text = "Só o catálogo (recomendado)\r\nCada peça é baixada na hora em que você clica nela."; r1.Checked = true; r1.SetBounds(24, 84, 510, 48); f.Controls.Add(r1);
            RadioButton r2 = new RadioButton(); r2.Text = string.Format("Baixar todas as peças agora\r\n{0} arquivos, cerca de {1:0.0} GB depois de extraídos. Demora.", faltam.Count, bytes / 1073741824.0); r2.SetBounds(24, 138, 510, 48); f.Controls.Add(r2);
            if (faltam.Count == 0) r2.Enabled = false;
            ProgressBar barra = new ProgressBar(); barra.SetBounds(20, 200, 520, 22); barra.Minimum = 0; barra.Maximum = 1000; barra.Visible = false; f.Controls.Add(barra);
            Label det = Tema.Rotulo(f, "", 20, 226, 520, 22); det.ForeColor = Tema.Suave;
            Button go = Tema.Botao_(f, "Instalar", 300, 252, 120, 34, false);
            Button cancel = Tema.Botao_(f, "Cancelar", 430, 252, 110, 34, true);

            bool concluido = false, rodando = false; volatile_ cancelar = new volatile_();
            long feitoBytes = 0; int criados = 0; List<string> falhas = new List<string>();
            cancel.Click += delegate { if (rodando) { cancelar.V = true; cancel.Enabled = false; st.Text = "Cancelando..."; } else f.Close(); };
            f.FormClosing += delegate { if (rodando) cancelar.V = true; };

            go.Click += delegate
            {
                bool tudo = r2.Checked;
                r1.Visible = false; r2.Visible = false; go.Enabled = false; rodando = true;
                if (!tudo)
                {
                    st.Text = "Instalando..."; Finalizar(tudo); concluido = true; rodando = false; f.Close(); return;
                }
                st.Text = "Baixando as peças... pode fechar e abrir de novo depois: o que já foi baixado é mantido."; barra.Visible = true;
                System.Windows.Forms.Timer tm = new System.Windows.Forms.Timer(); tm.Interval = 300;
                tm.Tick += delegate
                {
                    long fb = Interlocked.Read(ref feitoBytes);
                    barra.Value = bytes > 0 ? (int)Math.Min(1000, 1000 * fb / bytes) : 1000;
                    det.Text = string.Format("{0:0} de {1:0} MB  |  {2} arquivos prontos  |  {3} falhas", fb / 1048576.0, bytes / 1048576.0, criados, falhas.Count);
                };
                tm.Start();
                // agrupa por endereco: um zip pode ter varias pecas
                Dictionary<string, List<Item>> grupos = new Dictionary<string, List<Item>>();
                foreach (Item it in faltam) { List<Item> l; if (!grupos.TryGetValue(it.U, out l)) { l = new List<Item>(); grupos[it.U] = l; } l.Add(it); }
                Thread th = new Thread(delegate()
                {
                    ParallelOptions po = new ParallelOptions(); po.MaxDegreeOfParallelism = 6;
                    Parallel.ForEach(grupos, po, delegate(KeyValuePair<string, List<Item>> g)
                    {
                        if (cancelar.V) return;
                        string tmp = Path.Combine(Path.GetTempPath(), Guid.NewGuid().ToString() + ".bin");
                        long peso = 0; foreach (Item it in g.Value) peso += it.S;
                        try
                        {
                            bool bom = false;
                            for (int tent = 1; tent <= 4 && !bom && !cancelar.V; tent++)
                            {
                                try { Rede.Baixar(g.Key, tmp, delegate(long l, long tt) { return cancelar.V; }); bom = true; }
                                catch { Thread.Sleep(2000 * tent); }
                            }
                            if (!bom) { if (!cancelar.V) lock (falhas) falhas.Add("download falhou: " + g.Key); return; }
                            foreach (Item it in g.Value)
                            {
                                try { Pecas.Instalar(it, tmp); Interlocked.Increment(ref criados); }
                                catch (Exception ex) { lock (falhas) falhas.Add(it.D + " -> " + ex.Message); }
                            }
                        }
                        finally { try { if (File.Exists(tmp)) File.Delete(tmp); } catch { } Interlocked.Add(ref feitoBytes, peso); }
                    });
                    f.BeginInvoke((Action)delegate
                    {
                        tm.Stop(); rodando = false;
                        if (!cancelar.V)
                        {
                            Finalizar(true); concluido = true;
                            if (falhas.Count > 0) { try { File.WriteAllLines(Path.Combine(Program.Root, "falhas.txt"), falhas.ToArray(), new UTF8Encoding(true)); } catch { } }
                        }
                        f.Close();
                    });
                });
                th.IsBackground = true; th.Start();
            };
            f.ShowDialog();
            return concluido;
        }

        class volatile_ { public volatile bool V; }

        static void Finalizar(bool tudo)
        {
            Cfg.Set("modo", tudo ? "tudo" : "demanda");
            Sistema.Protocolo();
            Listas.Baixadas(); Listas.Extras(); try { Listas.Estoque(); } catch { }
            try { Sistema.Atalhos(false); } catch { }
        }
    }

    // ------------------------------------------------------------------ atualizacao e abertura do catalogo
    static class Abrir
    {
        public static void Rodar()
        {
            string ramo = Program.Ramo; bool teste = ramo != "main";
            string verArq = Path.Combine(Program.Root, "versao.txt");
            string remoto = "", local;
            if (teste) { try { remoto = Rede.Sha(ramo, 4000); Program.Ref = remoto; } catch { } local = Cfg.Get("testeVer"); }
            else { try { remoto = Rede.Texto("versao.txt", 4000).Trim(); } catch { } local = File.Exists(verArq) ? File.ReadAllText(verArq).Trim() : ""; }
            if (remoto != "" && remoto != local)
            {
                Form splash = Splash(teste ? "Carregando a versão de teste..." : "Atualizando o catálogo...");
                Task t = Task.Factory.StartNew(delegate() { try { Atualizar(remoto); } catch { } });
                while (!t.IsCompleted) { Application.DoEvents(); Thread.Sleep(30); }
                splash.Close();
                // modo "tudo": baixa em segundo plano as pecas novas que apareceram
                if (Cfg.Get("modo") == "tudo") { try { BaixarNovas(); } catch { } }
            }
            try { ModoTeste.Js(); } catch { }
            try { Sistema.Protocolo(); } catch { }
            try { Listas.Extras(); }
            catch (Exception ex) { try { File.WriteAllText(Path.Combine(Program.Root, "extras.js"), "window.EXTRAS = [];\r\nwindow.EXTRAS_ERROS = " + Json.S().Serialize(new object[] { new Dictionary<string, object> { { "n", "lista das peças da equipe" }, { "e", ex.GetType().Name + ": " + ex.Message } } }) + ";", new UTF8Encoding(false)); } catch { } }
            try { Listas.Baixadas(); } catch { }
            try { Listas.Estoque(); } catch { }
            try { Sistema.Atalhos(true); } catch { }
            AbrirCatalogo();
        }

        // baixa catalogo, manifesto e o proprio programa (trocado na proxima abertura) da versao publicada ou do ramo de teste.
        // remoto = versao.txt publicada, ou o commit do ramo de teste. Lanca excecao se nao conseguir.
        public static void Atualizar(string remoto)
        {
            bool teste = Program.Ramo != "main";
            string log = Path.Combine(Program.Root, "atualizacao.log");
            try
            {
                Rede.Arquivo("catalogo.html", Path.Combine(Program.Root, "catalogo.html"));
                Rede.Arquivo("manifesto.json", Path.Combine(Program.Root, "manifesto.json"));
                Rede.Arquivo("FTC_CAD.exe", Program.Exe + ".novo");      // troca na proxima abertura
                if (teste) Cfg.Set("testeVer", remoto); else File.WriteAllText(Path.Combine(Program.Root, "versao.txt"), remoto);
                File.AppendAllText(log, DateTime.Now.ToString("yyyy-MM-dd HH:mm") + "  atualizado para " + (teste ? "teste " + Program.Ramo + " " + remoto.Substring(0, 7) : remoto) + "\r\n");
            }
            catch (Exception ex)
            {
                try { File.AppendAllText(log, DateTime.Now.ToString("yyyy-MM-dd HH:mm") + "  sem atualização (" + ex.Message + ")\r\n"); } catch { }
                throw;
            }
        }

        static void BaixarNovas()
        {
            List<Item> novas = new List<Item>();
            foreach (Item it in Manifesto.Ler())
                if (!Manifesto.Tudo_Pular(it) && it.S <= 20L * 1048576 && !File.Exists(Manifesto.Destino(it))) novas.Add(it);
            if (novas.Count == 0) return;
            Dictionary<string, List<Item>> grupos = new Dictionary<string, List<Item>>();
            foreach (Item it in novas) { List<Item> l; if (!grupos.TryGetValue(it.U, out l)) { l = new List<Item>(); grupos[it.U] = l; } l.Add(it); }
            Form splash = Splash("Baixando " + novas.Count + " peças novas...");
            Task t = Task.Factory.StartNew(delegate()
            {
                ParallelOptions po = new ParallelOptions(); po.MaxDegreeOfParallelism = 6;
                Parallel.ForEach(grupos, po, delegate(KeyValuePair<string, List<Item>> g)
                {
                    string tmp = Path.Combine(Path.GetTempPath(), Guid.NewGuid().ToString() + ".bin");
                    try { Rede.Baixar(g.Key, tmp, null); foreach (Item it in g.Value) { try { Pecas.Instalar(it, tmp); } catch { } } }
                    catch { }
                    finally { try { if (File.Exists(tmp)) File.Delete(tmp); } catch { } }
                });
            });
            while (!t.IsCompleted) { Application.DoEvents(); Thread.Sleep(30); }
            splash.Close();
        }

        public static Form Splash(string texto)
        {
            Form f = new Form();
            f.AutoScaleDimensions = new SizeF(96F, 96F); f.AutoScaleMode = AutoScaleMode.Dpi;
            f.FormBorderStyle = FormBorderStyle.None; f.StartPosition = FormStartPosition.CenterScreen; f.ClientSize = new Size(360, 96);
            f.BackColor = Tema.Campo; f.ForeColor = Tema.Texto; f.TopMost = true; f.ShowInTaskbar = false; f.Font = new Font("Segoe UI", 9.75F);
            Label l = Tema.Rotulo(f, "Catálogo FTC_CAD", 20, 14, 320, 26); l.Font = new Font("Segoe UI Semibold", 12F); l.ForeColor = Tema.Titulo;
            Tema.Rotulo(f, texto, 20, 44, 320, 22);
            ProgressBar b = new ProgressBar(); b.Style = ProgressBarStyle.Marquee; b.MarqueeAnimationSpeed = 30; b.SetBounds(20, 72, 320, 8); f.Controls.Add(b);
            f.Show(); Application.DoEvents(); return f;
        }

        static void AbrirCatalogo()
        {
            string cat = Path.Combine(Program.Root, "catalogo.html");
            if (!File.Exists(cat)) { Tema.Msg("Não achei o catalogo.html nesta pasta.", "FTC_CAD", MessageBoxButtons.OK, MessageBoxIcon.Warning); return; }
            string pf86 = Environment.GetEnvironmentVariable("ProgramFiles(x86)"), pf = Environment.GetEnvironmentVariable("ProgramFiles"), la = Environment.GetEnvironmentVariable("LOCALAPPDATA");
            List<string> c = new List<string>();
            if (pf86 != null) c.Add(Path.Combine(pf86, @"Microsoft\Edge\Application\msedge.exe"));
            if (pf != null) { c.Add(Path.Combine(pf, @"Microsoft\Edge\Application\msedge.exe")); c.Add(Path.Combine(pf, @"Google\Chrome\Application\chrome.exe")); }
            if (pf86 != null) c.Add(Path.Combine(pf86, @"Google\Chrome\Application\chrome.exe"));
            if (la != null) c.Add(Path.Combine(la, @"Google\Chrome\Application\chrome.exe"));
            foreach (string b in c)
                if (File.Exists(b)) { Process.Start(b, "--app=\"" + new Uri(cat).AbsoluteUri + "\""); return; }
            Process.Start(cat);
        }
    }

    // ------------------------------------------------------------------ programa
    static class Program
    {
        public const string Raiz = "https://raw.githubusercontent.com/aragaojonnas-png/ftc-cad-catalogo/";
        // modo teste (so neste computador): config "ramo" = branch de onde o app se atualiza ("main" = versao publicada)
        public static string Ramo { get { return ModoTeste.Valido(Cfg.Get("ramo")) ? Cfg.Get("ramo") : "main"; } }
        public static string Ref;       // commit do ramo de teste lido ao abrir (o raw por commit nao fica em cache velho)
        public static string Base
        {
            get
            {
                string r = Ramo; if (r == "main") return Raiz + "main/";
                string c = Ref ?? Cfg.Get("testeVer");
                return Raiz + (Regex.IsMatch(c ?? "", "^[0-9a-f]{40}$") ? c : r) + "/";
            }
        }
        public static string Root, Exe;

        [STAThread]
        static int Main(string[] args)
        {
            try { Sistema.SetProcessDPIAware(); } catch { }
            Application.EnableVisualStyles(); Application.SetCompatibleTextRenderingDefault(false);
            Exe = Application.ExecutablePath; Root = Path.GetDirectoryName(Exe);
            Rede.Preparar();
            TrocarVersao();
            try
            {
                string a = args.Length > 0 ? args[0] : "";
                if (a.StartsWith("ftccad://", StringComparison.OrdinalIgnoreCase))
                {
                    string acao = Regex.Match(a, @"^ftccad://([a-z]+)", RegexOptions.IgnoreCase).Groups[1].Value.ToLowerInvariant();
                    string arq = null; Match m = Regex.Match(a, @"[?&]arquivo=([^&]+)");
                    if (m.Success) arq = Uri.UnescapeDataString(m.Groups[1].Value);
                    if (acao == "baixar") { if (arq != null) Baixar.Rodar(arq); }
                    else if (acao == "remover") { if (arq != null) Remover.Rodar(arq); }
                    else if (acao == "editar") { if (arq != null) Editar.Rodar(arq); }
                    else if (acao == "abrir") { if (arq != null) PastaPeca.Abrir(arq); }
                    else if (acao == "pasta") TrocarPasta.Rodar();
                    else if (acao == "teste")
                    {
                        Match mr = Regex.Match(a, @"[?&]ramo=([^&]+)");
                        if (mr.Success) ModoTeste.Trocar(Uri.UnescapeDataString(mr.Groups[1].Value));
                    }
                    else if (acao == "stl")
                    {
                        Match mf = Regex.Match(a, @"[?&]f=([^&]+)"), md = Regex.Match(a, @"[?&]pd=([^&]+)");
                        if (arq != null && mf.Success && md.Success) GerarStl.Rodar(arq, Uri.UnescapeDataString(mf.Groups[1].Value), Uri.UnescapeDataString(md.Groups[1].Value));
                    }
                    else if (acao == "estoque")
                    {
                        if (arq != null)
                        {
                            Match mt = Regex.Match(a, @"[?&]tem=(\d)"), mq = Regex.Match(a, @"[?&]qtd=(\d{1,6})");
                            EstoqueEquipe.Definir(arq, mt.Success && mt.Groups[1].Value == "1", mq.Success ? int.Parse(mq.Groups[1].Value) : 0);
                        }
                    }
                    else Adicionar.Rodar();
                    return 0;
                }
                if (a == "--instalar" || Cfg.Get("modo") == "") { if (!Instalacao.Rodar()) return 0; }
                Abrir.Rodar();
            }
            catch (Exception ex)
            {
                Tema.Msg("Erro: " + ex.Message, "FTC_CAD", MessageBoxButtons.OK, MessageBoxIcon.Error);
                return 1;
            }
            return 0;
        }

        // aplica a versao nova do proprio programa baixada na abertura anterior (o Windows deixa renomear um .exe em uso)
        static void TrocarVersao()
        {
            try
            {
                string novo = Exe + ".novo", velho = Exe + ".velho";
                if (File.Exists(velho)) { try { File.Delete(velho); } catch { } }
                if (File.Exists(novo) && new FileInfo(novo).Length > 10000)
                {
                    File.Move(Exe, velho); File.Move(novo, Exe);
                    string[] ca = Environment.GetCommandLineArgs();
                    Process.Start(Exe, ca.Length > 1 ? "\"" + ca[1] + "\"" : "");
                    Environment.Exit(0);
                }
            }
            catch { }
        }
    }
}
