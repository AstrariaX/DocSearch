using System;
using System.IO;
using System.Linq;
using System.Text;
using System.Net.Http;
using System.Net.Http.Headers;
using System.Diagnostics;
using System.Threading.Tasks;
using System.Security.Cryptography;
using System.Web.Script.Serialization;
using Row = System.Collections.Generic.Dictionary<string,object>;

sealed class Service : IDisposable {
    static readonly string root = AppDomain.CurrentDomain.BaseDirectory;
    readonly JavaScriptSerializer json = new JavaScriptSerializer { MaxJsonLength=16777216 };
    readonly HttpClient client = new HttpClient(new HttpClientHandler { UseProxy=false, AllowAutoRedirect=false }) {
        Timeout=TimeSpan.FromMinutes(3)
    };
    Process process;
    public async Task Start(Action<string> report, bool test) {
        var dir = Path.Combine(root,"app");
        var local=Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData),"DocSearch","Desktop21");
        Directory.CreateDirectory(local);
        string settings=Path.Combine(local,"local.dat");
        if(!File.Exists(settings)){
            byte[] random=new byte[32];
            using(var rng=RandomNumberGenerator.Create())rng.GetBytes(random);
            var content=Encoding.UTF8.GetBytes("DB_PASSWORD="+BitConverter.ToString(random).Replace("-","")+"\n");
            var temp=settings+"."+Guid.NewGuid().ToString("N");
            File.WriteAllBytes(temp,ProtectedData.Protect(content,null,DataProtectionScope.CurrentUser));
            try {File.Move(temp,settings);} catch(IOException){if(!File.Exists(settings))throw;File.Delete(temp);}
        }
        byte[] cfg = ProtectedData.Unprotect(File.ReadAllBytes(settings),null,DataProtectionScope.CurrentUser);
        var start = new ProcessStartInfo(Path.Combine(root,@"runtime\python.exe"),
                        "-I -B -X utf8 -u server.py" + (test ? " --test" : "")) {
            WorkingDirectory=dir, CreateNoWindow=true, UseShellExecute=false,
            RedirectStandardInput=true, RedirectStandardOutput=true, RedirectStandardError=true,
            StandardOutputEncoding=Encoding.UTF8
        };
        foreach (var key in new[]{"COMPOSE_FILE","COMPOSE_PROJECT_NAME","DOCKER_CONTEXT","DOCKER_HOST","DB_PASSWORD","DB_NAME","DB_USER","DB_PORT","DB_HOST"})
            start.EnvironmentVariables.Remove(key);
        var token = Guid.NewGuid().ToString("N")+Guid.NewGuid().ToString("N");
        process=Process.Start(start);
        process.BeginErrorReadLine();
        byte[] input = Encoding.ASCII.GetBytes(token+"\n"+Convert.ToBase64String(cfg)+"\n");
        process.StandardInput.BaseStream.Write(input,0,input.Length);
        process.StandardInput.BaseStream.Flush();
        Array.Clear(cfg,0,cfg.Length); Array.Clear(input,0,input.Length);
        for (;;) {
            var line = await process.StandardOutput.ReadLineAsync();
            if (line==null) throw new Exception("本地服务已退出，请检查运行环境。");
            if (line.StartsWith("!")) throw new Exception(line.Substring(1));
            if (line.StartsWith("PORT ")) {
                client.BaseAddress=new Uri("http://127.0.0.1:"+int.Parse(line.Substring(5))+"/api/");
                client.DefaultRequestHeaders.Authorization=new AuthenticationHeaderValue("Bearer",token);
                break;
            }
            report(line);
        }
        var health = (Row) await Call("health");
        if ((string)health["database"]!="connected" || (bool)health["mock"]) throw new Exception("文档库不可用");
    }
    public async Task<object> Call(string path,string verb="GET",object data=null) {
        using (var msg=new HttpRequestMessage(new HttpMethod(verb),path)) {
            if (data!=null) msg.Content=data as HttpContent ?? new StringContent(json.Serialize(data),Encoding.UTF8,"application/json");
            using (var res=await client.SendAsync(msg)) {
                var body = json.Deserialize<Row>(await res.Content.ReadAsStringAsync());
                if (!res.IsSuccessStatusCode) {
                    if ((int)res.StatusCode==400 && path=="documents" && verb=="POST")
                        throw new Exception("上传未成功。请检查内容是否重复、PDF 是否可提取文字、TXT 是否为 UTF-8。");
                    throw new Exception((string)((Row)body["error"])["message"]);
                }
                return body["data"];
            }
        }
    }
    public async Task<object> Upload(string file,string title,object category,object[] tags) {
        using(var form=new MultipartFormDataContent()) {
            form.Add(new StringContent(title),"title");
            if(category!=null) form.Add(new StringContent(category.ToString()),"category_id");
            foreach(var tag in tags) form.Add(new StringContent(tag.ToString()),"tag_ids");
            var part = new StreamContent(File.OpenRead(file));
            // Preserve UTF-8 names in the raw multipart header on .NET Framework.
            string name=Path.GetFileName(file);
            part.Headers.ContentType=new MediaTypeHeaderValue(name.EndsWith(".pdf",StringComparison.OrdinalIgnoreCase)?"application/pdf":"text/plain");
            part.Headers.TryAddWithoutValidation("Content-Disposition","form-data; name=\"file\"; filename*=UTF-8\'\'"+Uri.EscapeDataString(name));
            form.Add(part);
            return await Call("documents","POST",form);
        }
    }
    public void Dispose() {
        client.Dispose();
        if(process!=null) {
            try {process.StandardInput.Close();if(!process.WaitForExit(1250)) process.Kill();} catch(InvalidOperationException) {} catch(IOException) {}
            process.Dispose();
        }
    }
}
