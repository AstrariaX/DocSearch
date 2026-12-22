using System;
using System.IO;
using System.Linq;
using System.Windows;
using System.Windows.Controls;
using System.Windows.Media;
using System.Windows.Media.Imaging;
using System.Threading.Tasks;
using Row=System.Collections.Generic.Dictionary<string,object>;
partial class Desktop {
    static void Log(string msg){File.AppendAllText("verify.log",msg+Environment.NewLine);}
    void Shot(string name){
        var el=(FrameworkElement)win.Content;
        el.Measure(new Size(1090,690));el.Arrange(new Rect(0,0,1090,690));el.UpdateLayout();
        var bmp=new RenderTargetBitmap(1090,690,96,96,PixelFormats.Pbgra32);
        bmp.Render(el);var encoder=new PngBitmapEncoder();encoder.Frames.Add(BitmapFrame.Create(bmp));
        using(var stream=File.Create(name+".png"))encoder.Save(stream);
    }
    int Check(Application app){
        app.ShutdownMode=ShutdownMode.OnExplicitShutdown;
        app.Startup+=async delegate{
            File.WriteAllText(testing?"verify.log":"check.log","Desktop verification\n");
            int code=1;
            try{
                if(!testing){
                    await Boot();
                    File.AppendAllText("check.log","PASS: normal startup and read-only dashboard\n");
                    code=0;
                    return;
                }
                await Run(Boot);Log("Boot and database OK");Shot("home");
                await VerifyFlow();Log("PASS");code=0;
            }catch(Exception ex){File.AppendAllText(testing?"verify.log":"check.log",ex.ToString());}
            finally{if(api!=null)api.Dispose();app.Shutdown(code);}
        };
        return app.Run();
    }
    async Task VerifyFlow(){
        string key="桌面验证"+Guid.NewGuid().ToString("N").Substring(0,8);
        string path=Path.GetFullPath(key+".txt");
        File.WriteAllText(path,"数据库事务与原子性。"+key+" 包含关键词和向量。");
        Exception failure=null;object cid=null,tid=null,did=null;
        try{
            cid=((Row)await api.Call("categories","POST",new{name=key}))["id"];
            tid=((Row)await api.Call("tags","POST",new{name=key}))["id"];
            await Show(2);await Edit(null,path);Log("Labels and editor OK");
            did=((Row)await api.Upload(path,key,cid,new[]{tid}))["id"];
            Log("Uploaded");
            var doc=(Row)await api.Call("documents/"+did);
            if((string)doc["filename"]!=Path.GetFileName(path)||!Equals(doc["category_id"],cid)||!Equals(((System.Collections.IEnumerable)doc["tag_ids"]).Cast<object>().Single(),tid))
                throw new Exception("Multipart mismatch: "+doc["filename"]);
            await api.Call("documents/"+did,"PUT",new{title=key+"测试",category_id=cid,tag_ids=new[]{tid}});
            Log("Saved");
            await Show(1);Shot("docs");Log("Unicode file, model, upload, metadata OK");
            await Show(0);
            var card=(StackPanel)((Border)body.Children[0]).Child;
            var row=(DockPanel)card.Children[1];
            row.Children.OfType<TextBox>().Single().Text=key;
            row.Children.OfType<Button>().Single().RaiseEvent(new RoutedEventArgs(Button.ClickEvent));
            while(working)await Task.Delay(100);
            Shot("search");
            var records=Rows(((Row)await api.Call("history"))["items"]).Where(x=>(string)x["query"]==key&&Count(x,"result_count")>0);
            if(records.Select(x=>x["mode"]).Distinct().Count()!=2)throw new Exception("Search did not return both modes: "+status.Text);
            await Show(3);Shot("stats");Log("Dual search, history, statistics OK");
        }catch(Exception ex){failure=ex;}
        {
            if(did!=null)await api.Call("documents/"+did,"DELETE");
            if(tid!=null)await api.Call("tags/"+tid,"DELETE");
            if(cid!=null)await api.Call("categories/"+cid,"DELETE");
            File.Delete(path);
        }
        if(failure!=null)System.Runtime.ExceptionServices.ExceptionDispatchInfo.Capture(failure).Throw();
        await Show(1);
        if(Rows(((Row)await api.Call("documents"))["items"]).Any(x=>Equals(x["id"],did)))throw new Exception("Delete failed");
        Log("Cleanup OK");
        string pdf=Path.Combine(AppDomain.CurrentDomain.BaseDirectory,"fixtures","index.pdf");
        var pdfId=((Row)await api.Upload(pdf,key,null,new object[0]))["id"];
        failure=null;
        try{
            foreach(string mode in new[]{"keyword","semantic"}){
                var hits=Rows(await api.Call("search/"+mode,"POST",new{query="Cosine",limit=5}));
                if(!hits.Any(x=>Equals(x["document_id"],pdfId)&&Count(x,"page_no")==2))throw new Exception("PDF page failed");
            }
        }catch(Exception ex){failure=ex;}
        await api.Call("documents/"+pdfId,"DELETE");
        if(failure!=null)throw failure;
        Log("PDF page 2 in both modes OK");
    }
}
