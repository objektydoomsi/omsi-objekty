using System.Linq;
using System.Collections.Generic;
using System;
using System.IO;
using System.Net;
using System.Text;
using System.Drawing;
using System.Windows.Forms;
using System.Threading.Tasks;
using System.Text.RegularExpressions;
class Cloud11:Form {
 TextBox url=new TextBox(),token=new TextBox(),input=new TextBox(),job=new TextBox();
 
 Label msg=new Label();
 Button run=new Button(),resume=new Button(),check=new Button(),file=new Button(),reset=new Button();
 bool busy;
 static string address="",secret="",last="";
 static readonly string Downloads=Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.MyDocuments),"Silnice Studio C11");
 const long Limit=1000000000L;
 static long Footprint(string path){
 if(!Directory.Exists(path))return 0;
 long total=4096;
 foreach(var f in new DirectoryInfo(path).EnumerateFileSystemInfos()){
 if((f.Attributes&FileAttributes.ReparsePoint)!=0)throw new IOException("Nelze bezpečně změřit odkaz "+f.Name);
 var file=f as FileInfo;
 total=checked(total+(file==null?Footprint(f.FullName):4096+((file.Length+4095)/4096)*4096));
 }
 return total;
 }
 internal static bool Fits(long existing,long zip,long expanded){
 return existing>=0&&zip>0&&zip<=120000000L&&expanded>0&&expanded<Limit&&existing<=Limit-zip-expanded-16384;
 }
 static long Used(string folder){
 // Reserve for older versions, working sources and externally distributed copies.
 long n=450000000L+Footprint(folder);
 string local=Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData),"SilniceCZ");
 n+=Footprint(local);
 string root=Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.ProgramFilesX86),@"Steam\steamapps\common\OMSI 2");
 foreach(string sub in new[]{"maps","Sceneryobjects","Splines",@"Vehicles\MAN_NL_NG"}){
 string p=Path.Combine(root,sub);if(!Directory.Exists(p))continue;
 foreach(var dir in Directory.GetDirectories(p,"Studio58*"))n+=Footprint(dir);
 foreach(var file in Directory.GetFiles(p,"Studio58*.hof"))n+=8192+new FileInfo(file).Length;
 }
 if(Directory.Exists(folder))foreach(var path in Directory.GetFiles(folder,"*.zip.reserve")){
 long bytes;
 if(File.Exists(Path.ChangeExtension(path,null))&&long.TryParse(File.ReadAllText(path),out bytes)&&bytes>0)n=checked(n+bytes);
 }
 return n;
 }
 static void Budget(string path,long zip,long expanded){
 string dir=Path.GetDirectoryName(Path.GetFullPath(path));
 if(!Fits(Used(dir),zip,expanded))throw new IOException("Stažení by překročilo rozpočet 1 GB včetně rezervy na rozbalení. Zkontrolujte starší balíčky v Dokumentech.");
 if(new DriveInfo(Path.GetPathRoot(dir)).AvailableFreeSpace<zip+expanded+50000000)throw new IOException("Na disku není dost místa pro bezpečné stažení.");
 }
 [STAThread] static void Main(){
 ServicePointManager.SecurityProtocol=SecurityProtocolType.Tls12;
 Application.EnableVisualStyles();Application.Run(new Cloud11());
 }
 ComboBox mode=new ComboBox();
 public Cloud11(){
 Text="Silnice Studio C11   /   Zdarma";ClientSize=new Size(604,552);Font=new Font("Segoe UI",10);BackColor=Color.White;StartPosition=FormStartPosition.CenterParent;FormBorderStyle=FormBorderStyle.FixedDialog;MaximizeBox=false;
 label("Budovy na serveru",20,19,540,32).Font=new Font("Segoe UI",16,FontStyle.Bold);
 label("Linka 58   /   29 domů   •   skutečné fotografie   •   limit 1 GB",22,57,560,26);
 label("GitHub • vlastník/repozitář nebo URL serveru",22,91,380,23);add(url,22,116,407,29);url.Text=address==""?"objektydoomsi/omsi-objekty":address;
 button(check,"Ověřit server",438,113,144);
 label("Token GitHubu (Actions) nebo klíč vlastního serveru",22,150,500,24);add(token,22,176,560,28);token.UseSystemPasswordChar=true;token.Text=secret;
 label("Vlastní server • ZIP s vyber.json (seznam ID domů)",22,212,566,24);
 add(input,22,238,329,28);input.ReadOnly=true;button(file,"Vybrat ZIP",357,235,111);button(reset,"Linka 58",475,235,107);
 add(mode,22,280,560,35);mode.DropDownStyle=ComboBoxStyle.DropDownList;
 mode.Items.Add("GitHub Actions   /   objekty linky 58");
 mode.Items.Add("GitHub Actions   /   vlastní studio-c11/input.zip v repozitáři");
 mode.Items.Add("Vlastní server   /   objekty linky 58 nebo vybraný ZIP");
 mode.SelectedIndexChanged+=(a,b)=>{bool gh=mode.SelectedIndex<2;file.Enabled=reset.Enabled=input.Enabled=!gh;token.Clear();job.Clear();if(gh&&url.Text.Contains("://"))url.Clear();if(!gh&&!url.Text.Contains("://"))url.Clear();msg.Text=gh?"Na GitHubu musí být nasazený workflow silnice-c11.yml. Klíč zůstane jen v paměti. Výsledek najdete v Dokumentech ve složce Silnice Studio C11.":"Vybraný ZIP se celý odešle na váš server. Bez souboru se vytvoří sada 29 domů.";};
 label("ID úlohy pro opětovné stažení",22,322,550,22);add(job,22,347,383,27);job.Text=last;
 button(resume,"Načíst výsledek",411,344,171);
 add(msg,22,391,555,78);mode.SelectedIndex=0;token.Text=secret;job.Text=last;
 button(run,"Spustit na serveru",22,482,560);run.Height=45;run.BackColor=Color.FromArgb(17,97,96);run.ForeColor=Color.White;
 file.Click+=(s,e)=>{using(var dlg=new OpenFileDialog{Filter="Výběr domů (vyber.json)|*.zip"})if(dlg.ShowDialog()==DialogResult.OK)input.Text=dlg.FileName;};
 reset.Click+=(s,e)=>input.Clear();
 check.Click+=async(s,e)=>await Execute(0);
 run.Click+=async(s,e)=>await Execute(1);
 resume.Click+=async(s,e)=>await Execute(2);
 FormClosing+=(s,e)=>{if(busy){e.Cancel=true;msg.Text="Čekám na server. ID úlohy lze použít i později.";}};}
 void add(Control c,int x,int y,int w,int h){Controls.Add(c);c.SetBounds(x,y,w,h);}
 Label label(string text,int x,int y,int w,int h){var l=new Label{Text=text};add(l,x,y,w,h);return l;}
 void button(Button b,string t,int x,int y,int w){add(b,x,y,w,34);b.Text=t;b.FlatStyle=FlatStyle.Flat;b.FlatAppearance.BorderSize=0;b.BackColor=Color.FromArgb(228,241,241);}
 internal static string Request(string endpoint,string key,string path,string source=null,string output=null){
 Uri uri;
 if(!Uri.TryCreate(endpoint,UriKind.Absolute,out uri)||uri.Scheme!="https"&&!(uri.IsLoopback&&uri.Scheme=="http")||uri.UserInfo!=""||uri.Query!=""||uri.Fragment!="")throw new Exception("Zadejte adresu HTTPS svého serveru.");
 if(!Regex.IsMatch(key,@"^[A-Za-z0-9_+/=-]{32,128}$"))throw new Exception("Zadejte přístupový klíč ze serveru (nejméně 32 znaků).");
 var r=(HttpWebRequest)WebRequest.Create(endpoint.TrimEnd('/')+(output==null?path:path.Substring(0,path.Length-4)+"/info"));
 r.KeepAlive=false;if(uri.IsLoopback)r.Proxy=null;r.ServicePoint.Expect100Continue=false;r.AllowAutoRedirect=false;r.Timeout=180000;r.ReadWriteTimeout=180000;r.Headers["Authorization"]="Bearer "+key;
 if(source!=null){
 r.Method="POST";r.ContentLength=source==""?0:new FileInfo(source).Length;
 if(r.ContentLength>32000000||source!=""&&r.ContentLength==0)throw new Exception("Použijte neprázdný ZIP do 32 MB.");
 using(var dest=r.GetRequestStream()){if(source!="")using(var f=File.OpenRead(source))f.CopyTo(dest);}}
 try{using(var response=(HttpWebResponse)r.GetResponse()){
 if((int)response.StatusCode>=300)throw new Exception("Zadejte přímou adresu serveru bez přesměrování.");
 using(var stream=response.GetResponseStream()){
 if(output==null){using(var reader=new StreamReader(stream))return reader.ReadToEnd().Trim();}
 if(!response.ContentType.StartsWith("text/plain"))throw new Exception("Neplatná odpověď.");
 string[] meta;using(var rd=new StreamReader(stream))meta=rd.ReadToEnd().Split(' ');
 long size=long.Parse(meta[0]);if(size<22||size>120000000||meta.Length!=3)throw new Exception("Neplatná velikost balíčku.");
 long expanded=long.Parse(meta[2]);Budget(output,size,expanded);
 using(var f=new MemoryStream((int)size)){
 for(int i=0;f.Position<size;i++){
 long start=f.Position;for(int attempt=0;;attempt++){try{
 var req=(HttpWebRequest)WebRequest.Create(endpoint.TrimEnd('/')+path.Substring(0,path.Length-4)+"/part/"+i);
 req.AllowAutoRedirect=false;req.Timeout=60000;req.Headers["Authorization"]="Bearer "+key;if(uri.IsLoopback)req.Proxy=null;
 using(var res=(HttpWebResponse)req.GetResponse())using(var bytes=res.GetResponseStream()){
 if(res.StatusCode!=HttpStatusCode.OK||res.ContentLength!=Math.Min(size-start,524288L))throw new Exception("Chybí část ZIP.");
 bytes.CopyTo(f);if(f.Position-start!=res.ContentLength)throw new IOException("Přenos nebyl dokončen.");}break;}catch(Exception ex){if(attempt>=3||!(ex is IOException||ex is WebException))throw;f.Position=start;f.SetLength(start);System.Threading.Thread.Sleep(500*(attempt+1));}}}
 f.Position=0;using(var hash=System.Security.Cryptography.SHA256.Create())if(BitConverter.ToString(hash.ComputeHash(f)).Replace("-","").ToLowerInvariant()!=meta[1])throw new Exception("Kontrolní součet nesouhlasí.");
 SaveCloud(f,output);
 }
 return output;}}}
 catch(WebException ex){if(ex.Response==null)throw;using(var rd=new StreamReader(ex.Response.GetResponseStream()))throw new Exception(rd.ReadToEnd());}
 }
 static System.Web.Script.Serialization.JavaScriptSerializer json{get{return new System.Web.Script.Serialization.JavaScriptSerializer();}}
 static HttpWebRequest Api(string repo,string key,string suffix){
 if(!Regex.IsMatch(repo,@"^[A-Za-z0-9-]+/[A-Za-z0-9._-]+$")||repo.Contains("..")||repo.EndsWith("/."))throw new Exception("Použijte tvar vlastník/repozitář.");
 if(!Regex.IsMatch(key,@"^github_pat_[A-Za-z0-9_]{20,250}$"))throw new Exception("Vložte svůj fine-grained token GitHubu pro tento repozitář. Bez klíče spusťte workflow přímo na GitHubu.");
 var q=(HttpWebRequest)WebRequest.Create("https://api.github.com/repos/"+repo+"/actions/"+suffix);
 q.AllowAutoRedirect=false;q.UserAgent="Silnice-Studio-C11";q.Accept="application/vnd.github+json";q.Headers["Authorization"]="Bearer "+key;q.Headers["X-GitHub-Api-Version"]="2026-03-10";q.Timeout=60000;return q;
 }
 static Dictionary<string,object> JsonApi(string repo,string key,string suffix,string data=null){
 var q=Api(repo,key,suffix);
 if(data!=null){q.Method="POST";q.ContentType="application/json";byte[] bytes=Encoding.UTF8.GetBytes(data);q.ContentLength=bytes.Length;using(var s=q.GetRequestStream())s.Write(bytes,0,bytes.Length);}
 using(var res=q.GetResponse())using(var rd=new StreamReader(res.GetResponseStream()))return json.Deserialize<Dictionary<string,object>>(rd.ReadToEnd());
 }
 static long InspectZip(Stream s){
 s.Position=0;long sum=0;
 using(var z=new System.IO.Compression.ZipArchive(s,System.IO.Compression.ZipArchiveMode.Read,true)){
 if(z.Entries.Count<2||z.Entries.Count>16000)throw new IOException("Neplatný balíček.");
 foreach(var i in z.Entries){
 if(i.FullName.Contains("..")||i.FullName.Contains("\\")||i.FullName.StartsWith("/")||i.FullName.Contains(":")||i.Length>32000000)throw new IOException("Neočekávaný soubor.");
 sum=checked(sum+4096+4096*((i.Length+4095)/4096));}
 if(z.GetEntry("Instalace-C11.txt")==null)throw new IOException("Chybí identifikace C11.");}
 return sum;
 }
 static void SaveCloud(MemoryStream f,string output){
 long expanded=InspectZip(f);
 using(var gate=new System.Threading.Mutex(false,@"Local\SilniceStudioC11Disk")){
 if(!gate.WaitOne(12000))throw new IOException("Právě se ukládá jiná mapa.");
 try{
 Budget(output,f.Length,expanded);
 if(File.Exists(output))throw new IOException("Tento ZIP už je uložený.");
 f.Position=0;using(var result=new FileStream(output,FileMode.CreateNew,FileAccess.Write)){
 File.WriteAllText(output+".reserve",expanded.ToString());f.CopyTo(result);}
 }finally{gate.ReleaseMutex();}}
 }
 static void Artifact(string repo,string key,string id,string dest){
 var list=(object[])JsonApi(repo,key,"runs/"+id+"/artifacts")["artifacts"];
 var a=list.Cast<Dictionary<string,object>>().FirstOrDefault(x=>x["name"].ToString()=="Studio58_C11"&&!(bool)x["expired"]);
 if(a==null)throw new IOException("Výsledek není k dispozici nebo vypršel.");
 long size=Convert.ToInt64(a["size_in_bytes"]);Budget(dest,size,4096);
 var request=Api(repo,key,"artifacts/"+Convert.ToInt64(a["id"])+"/zip");
 using(var res=(HttpWebResponse)request.GetResponse()){
 Uri u;if(res.StatusCode!=HttpStatusCode.Found||!Uri.TryCreate(res.Headers["Location"],UriKind.Absolute,out u)||u.Scheme!="https")throw new IOException("GitHub neposlal odkaz na balíček.");
 var q=(HttpWebRequest)WebRequest.Create(u);q.AllowAutoRedirect=false;q.Timeout=120000;
 using(var f=new MemoryStream())using(var resp=q.GetResponse())using(var src=resp.GetResponseStream()){
 byte[] b=new byte[65536];int n;
 while((n=src.Read(b,0,b.Length))!=0){if(f.Length+n>120000000L)throw new IOException("ZIP přesahuje 120 MB.");f.Write(b,0,n);}
 if(f.Length!=size)throw new IOException("Neúplný přenos.");
 f.Position=0;using(var h=System.Security.Cryptography.SHA256.Create()){
 string actual="sha256:"+BitConverter.ToString(h.ComputeHash(f)).Replace("-","").ToLowerInvariant();
 if(!a.ContainsKey("digest")||actual!=Convert.ToString(a["digest"]))throw new IOException("Neshoduje se kontrolní součet.");}
 SaveCloud(f,dest);}}
 }
 async Task Github(int action,string repo,string key,string id){
 if(action==0){
 var state=await Task.Run(()=>JsonApi(repo,key,"workflows/silnice-c11.yml")["state"].ToString());
 long cost=await Task.Run(()=>Used(Downloads));msg.Text="GitHub • "+state+"   /   Po rezervách zbývá "+Math.Max(0,(Limit-cost)/1000000)+" MB.";return;}
 if(action==1){
 string src=mode.SelectedIndex==1?"custom":"line58";
 string payload=json.Serialize(new{ @ref="main",inputs=new{source=src}});
 id=await Task.Run(()=>JsonApi(repo,key,"workflows/silnice-c11.yml/dispatches",payload)["workflow_run_id"].ToString());}
 if(!Regex.IsMatch(id,@"^\d{1,20}$"))throw new Exception("Vložte číselné ID běhu GitHub Actions.");
 job.Text=last=id;
 for(int i=0;i<60;i++){
 msg.Text="GitHub zpracovává domy. ID úlohy si můžete zkopírovat.";
 var s=await Task.Run(()=>JsonApi(repo,key,"runs/"+id));
 if(Convert.ToString(s["status"])=="completed"){
 if(Convert.ToString(s["conclusion"])!="success")throw new Exception("Úloha nebyla dokončena. Zkontrolujte záznam v GitHub Actions.");
 Directory.CreateDirectory(Downloads);string dest=Path.Combine(Downloads,"Studio58_C11_GH_"+id+".zip");
 if(!File.Exists(dest)){msg.Text="Ověřuji ZIP a rozpočet 1 GB…";await Task.Run(()=>Artifact(repo,key,id,dest));}
 msg.Text="Hotovo. Soubor najdete zde\r\n"+dest;return;}
 await Task.Delay(5000);}
 msg.Text="Úloha pokračuje na GitHubu. Použijte Načíst výsledek.";}

 async Task Execute(int action){
 if(busy)return;busy=true;string host=url.Text.Trim(),key=token.Text.Trim(),src=input.Text,id=job.Text.Trim();
 foreach(Control c in new Control[]{url,token,mode,run,resume,check,reset,file})c.Enabled=false;
 job.ReadOnly=true;
 try{
 if(mode.SelectedIndex<2){address=host;secret=key;await Github(action,host,key,id);return;}
 msg.Text="Ověřuji server…";var status=await Task.Run(()=>Request(host,key,"/status"));
 if(!status.StartsWith("Studio11 "))throw new Exception("Neznámý server.");
 address=host;secret=key;
 if(action==0){long cost=await Task.Run(()=>Used(Downloads));msg.Text="Server C11 je dostupný. Zbývající rozpočet po rezervách je "+Math.Max(0,(Limit-cost)/1000000)+" MB.";return;}
 if(action==1){
 msg.Text="Předávám úlohu serveru…";id=await Task.Run(()=>Request(host,key,"/jobs/free",src));}
 if(!Regex.IsMatch(id,"^[a-f0-9]{32}$"))throw new Exception("Neplatné ID úlohy.");
 job.Text=last=id;
 for(int i=0;i<120;i++){
 string s=await Task.Run(()=>Request(host,key,"/jobs/"+id));
 if(s=="DONE"){
 Directory.CreateDirectory(Downloads);
 string dest=Path.Combine(Downloads,"Studio58_C11_"+id.Substring(0,12)+".zip");
 if(!File.Exists(dest)){msg.Text="Kontroluji limit 1 GB a stahuji výsledek…";await Task.Run(()=>Request(host,key,"/jobs/"+id+"/zip",null,dest));}
 msg.Text="Hotovo. Soubor najdete zde\r\n"+dest;return;}
 if(!s.StartsWith("RUN "))throw new Exception(s);
 msg.Text="Server zpracovává budovy • "+s.Substring(4)+"\r\nZkopírujte si ID pro pozdější stažení.";await Task.Delay(2000);}
 msg.Text="Úloha pokračuje na serveru. Zkopírujte si ID a použijte Načíst výsledek.";}
 catch(Exception e){msg.Text=e.Message;}
 finally{busy=false;job.ReadOnly=false;foreach(Control c in new Control[]{url,token,mode,run,resume,check,reset,file})c.Enabled=true;file.Enabled=reset.Enabled=input.Enabled=mode.SelectedIndex==2;}
 }
}

