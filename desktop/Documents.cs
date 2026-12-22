using System;
using System.IO;
using System.Linq;
using System.Windows;
using System.Windows.Controls;
using System.Threading.Tasks;
using Microsoft.Win32;
using Row=System.Collections.Generic.Dictionary<string,object>;

partial class Desktop {
    bool Confirm(string text){
        return MessageBox.Show(win,text,"确认删除",MessageBoxButton.YesNo,MessageBoxImage.Warning,MessageBoxResult.No)==MessageBoxResult.Yes;
    }
    async Task Pick(){
        var dlg=new OpenFileDialog{Title="添加本地文档",Filter="PDF 或 UTF-8 文本|*.pdf;*.txt",CheckFileExists=true};
        if(dlg.ShowDialog(win)==true)await Edit(null,dlg.FileName);
    }
    async Task Docs(int p) {
        var data=(Row)await api.Call("documents?page="+p+"&page_size=12");
        var docs=Rows(data["items"]);
        if(docs.Length==0&&p>1){await Docs(p-1);return;}
        Page(1);
        if(docs.Length==0)Box(body,30).Children.Add(Text("文档库为空。可直接拖入 PDF 或 TXT 文件。",15,muted));
        foreach(var doc in docs){
            var card=Box(body,16);
            var edit=Btn("查看和编辑",()=>Edit(doc,null));
            var remove=Btn("删除",async()=>{
                if(!Confirm("删除「"+doc["title"]+"」及其全部检索片段？此操作无法撤销。"))return;
                await api.Call("documents/"+doc["id"],"DELETE");await Docs(p);Report("文档已删除");
            },false,true);
            card.Children.Add(Across(Text((string)doc["title"],16,navy,true),Line(edit,remove)));
            card.Children.Add(Text(doc["filename"]+"    ·    "+Time(doc["created_at"]),13,muted,false,7));
            card.Children.Add(Text(Label(cats,doc["category_id"])+"     "+string.Join("   ",((System.Collections.IEnumerable)doc["tag_ids"]).Cast<object>().Select(id=>"#"+Label(tags,id,""))),13,teal));
        }
        Pager(data,Docs);
    }
    async Task Edit(Row doc,string path){
        bool upload=doc==null;
        if(upload){
            string ext=Path.GetExtension(path).ToLowerInvariant();
            if((ext!=".pdf"&&ext!=".txt")||!File.Exists(path))throw new Exception("请选择 PDF 或 UTF-8 TXT 文件。");
            long size=new FileInfo(path).Length;
            if(size==0||size>20971520) throw new Exception("文件不能为空，且不能超过 20 MB。");
        }else doc=(Row)await api.Call("documents/"+doc["id"]);
        await Labels();
        Page(1,upload?"添加文档":"文档详情");actions.Children.Clear();
        actions.Children.Add(Btn("返回文档库",()=>Show(1)));
        var form=Box(body,25);
        form.Children.Add(Text(upload?Path.GetFileName(path):doc["filename"]+"   ·   "+Time(doc["created_at"]),15,teal,true,20));
        form.Children.Add(Text("文档标题",14,navy,true,7));
        var title=new TextBox{MaxLength=200,Text=upload?Path.GetFileNameWithoutExtension(path):(string)doc["title"],Margin=new Thickness(0,0,0,18)};
        form.Children.Add(title);form.Children.Add(Text("分类",14,navy,true,7));
        var cat=Categories("未分类",upload?null:doc["category_id"]);cat.HorizontalAlignment=HorizontalAlignment.Left;
        form.Children.Add(cat);
        form.Children.Add(Text("\n标签",14,navy,true,10));
        var picks=new WrapPanel();form.Children.Add(picks);
        if(tags.Length==0)picks.Children.Add(Text("暂无标签，可在「分类和标签」中添加。",13,muted));
        foreach(var t in tags) picks.Children.Add(new CheckBox{Content=t["name"],Tag=t["id"],
            IsChecked=!upload&&((System.Collections.IEnumerable)doc["tag_ids"]).Cast<object>().Contains(t["id"]),Margin=new Thickness(0,0,21,12)});
        var save=Btn(upload?"导入并建立索引":"保存更改",async()=>{
            string text=title.Text.Trim();if(text.Length<1||text.Length>200)throw new Exception("标题请填写 1 至 200 字。");
            object[] ids=picks.Children.OfType<CheckBox>().Where(c=>c.IsChecked==true).Select(c=>c.Tag).ToArray();
            if(upload){
                Report("正在解析文档并生成向量，第一次加载模型需要一些时间…");
                await api.Upload(path,text,Selected(cat),ids);
            }else await api.Call("documents/"+doc["id"],"PUT",new{title=text,category_id=Selected(cat),tag_ids=ids});
            await Show(1);Report(upload?"已添加文档，可以开始检索。":"文档已更新");
        },true);
        save.HorizontalAlignment=HorizontalAlignment.Right;save.Margin=new Thickness(0,24,0,0);form.Children.Add(save);
    }
    void Dictionaries(){
        foreach(string path in new[]{"categories","tags"}){
            bool isCat=path=="categories";string label=isCat?"分类":"标签";int limit=isCat?80:40;
            var form=Box(body);
            form.Children.Add(Text(label,17,navy,true,12));
            var name=new TextBox{MaxLength=limit,ToolTip="新"+label+"名称"};
            form.Children.Add(Across(name,Btn("新建"+label,async()=>{
                if(name.Text.Trim()=="")throw new Exception("请填写"+label+"名称。");
                await api.Call(path,"POST",new{name=name.Text.Trim()});await Show(2);Report(label+"已创建");
            },true)));
            foreach(var item in isCat?cats:tags){
                var edit=new TextBox{Text=(string)item["name"],MaxLength=limit};
                var rename=Btn("保存",async()=>{
                    if(edit.Text.Trim()=="")throw new Exception("名称不能为空。");
                    await api.Call(path+"/"+item["id"],"PUT",new{name=edit.Text.Trim()});await Show(2);Report(label+"已更新");
                });
                var remove=Btn("删除",async()=>{
                    if(!Confirm("删除"+label+"「"+item["name"]+"」？"+(isCat?"相关文档将变为未分类。":"将解除与文档的关联。")))return;
                    await api.Call(path+"/"+item["id"],"DELETE");await Show(2);Report(label+"已删除");
                },false,true);
                var line=Across(edit,Line(rename,remove));line.Margin=new Thickness(0,12,0,0);form.Children.Add(line);
            }
        }
    }
}
