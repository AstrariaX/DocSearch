using System;
using System.Linq;
using System.Threading.Tasks;
using System.Windows;
using System.Windows.Controls;
using System.Windows.Input;
using System.Windows.Controls.Primitives;
using Row=System.Collections.Generic.Dictionary<string,object>;

partial class Desktop {
    Row[] cats,tags;
    static Row[] Rows(object data){return ((System.Collections.IEnumerable)data).Cast<Row>().ToArray();}
    async Task Labels(){cats=Rows(await api.Call("categories"));tags=Rows(await api.Call("tags"));}
    static string Label(Row[] rows,object id,string fallback="未分类"){
        var match=rows.FirstOrDefault(x=>Equals(x["id"],id));return match==null?fallback:(string)match["name"];
    }
    ComboBox Categories(string first,object id=null){
        return Combo(new[]{first}.Concat(cats.Select(c=>(string)c["name"])),160,Array.FindIndex(cats,c=>Equals(c["id"],id))+1);
    }
    object Selected(ComboBox choice){return choice.SelectedIndex>0?cats[choice.SelectedIndex-1]["id"]:null;}
    static string Time(object t){return DateTimeOffset.Parse((string)t).ToLocalTime().ToString("yyyy-MM-dd  HH:mm");}
    static int Count(Row row,string key){return row.ContainsKey(key)?Convert.ToInt32(row[key]):0;}
    static void Tiles(Panel parent,string[] labels,int[] values){
        var grid=new UniformGrid{Columns=labels.Length};
        parent.Children.Add(grid);
        for(int i=0;i<labels.Length;i++){
            var card=Box(grid,17);
            ((Border)card.Parent).Margin=new Thickness(i==0?0:5,0,i==labels.Length-1?0:5,15);
            card.Children.Add(Text(labels[i],13,muted,false,5));
            card.Children.Add(Text(values[i].ToString("N0"),26,i==0?teal:navy,true));
        }
    }
    async Task Search(string initial=""){
        var pad=Box(body,23);
        pad.Children.Add(Text("搜索文档内容",16,navy,true,12));
        var query=new TextBox{Text=initial,FontSize=16,MaxLength=500,MinHeight=44};
        var mode=Combo(new[]{"双检索对照","关键词检索","语义检索"},143);
        var cat=Categories("全部分类");
        var limit=Combo(new[]{"5 条","10 条","20 条","50 条"},91);
        var result=new StackPanel();
        Func<Task> send=async ()=>{
            string q=query.Text.Trim();
            if(q=="")throw new Exception("请输入检索词。");
            Report("正在检索，首次语义检索需要加载本地模型…");
            var payload=new {query=q,category_id=Selected(cat),limit=new[]{5,10,20,50}[limit.SelectedIndex]};
            result.Children.Clear();
            var columns=new UniformGrid{Columns=mode.SelectedIndex==0?2:1};
            result.Children.Add(columns);
            int errors=0;
            foreach(string m in new[]{"keyword","semantic"}){
                bool sem=m=="semantic";
                if((mode.SelectedIndex==1&&sem)||(mode.SelectedIndex==2&&!sem))continue;
                var col=new StackPanel{Margin=columns.Columns==1?new Thickness(0):new Thickness(sem?6:0,0,sem?0:6,0)};
                columns.Children.Add(col);
                try{
                    var hits=Rows(await api.Call("search/"+m,"POST",payload));
                    col.Children.Add(Text((sem?"语义":"关键词")+"检索   ·   "+hits.Length+" 条",16,navy,true,10));
                    if(hits.Length==0) Box(col).Children.Add(Text("未找到匹配内容，试试其他检索词或分类。",14,muted));
                    foreach(var hit in hits){
                        var panel=Box(col,16);
                        panel.Children.Add(Text((string)hit["title"],16,navy,true,6));
                        string loc=hit["page_no"]==null?"分块 "+hit["chunk_index"]:"第 "+hit["page_no"]+" 页";
                        panel.Children.Add(Text(hit["filename"]+"   ·   "+loc+(sem?"   ·   相似度 "+Convert.ToDouble(hit["similarity"]).ToString("F3"):""),12,teal,false,9));
                        panel.Children.Add(Text((string)hit["content"],14,"#364F63"));
                        var copy=Btn("复制片段",()=>{Clipboard.SetText((string)hit["content"]);Report("已复制");return Task.FromResult(0);});
                        copy.HorizontalAlignment=HorizontalAlignment.Right;copy.Margin=new Thickness(0,10,0,0);
                        panel.Children.Add(copy);
                    }
                }catch(Exception ex){errors++;Box(col).Children.Add(Text((sem?"语义":"关键词")+"检索失败  "+ex.Message,14,red));}
            }
            Report(errors==0?"检索完成   ·   "+q:"部分检索未完成，请查看提示。");
        };
        var go=Btn("开始检索",send,true);go.Width=112;
        query.KeyDown+=async(s,e)=>{if(e.Key==Key.Enter){e.Handled=true;await Run(send);}};
        pad.Children.Add(Across(query,go));
        var filters=Line(mode,cat,limit);filters.Margin=new Thickness(0,14,0,0);pad.Children.Add(filters);
        body.Children.Add(result);
        var stats=(Row)await api.Call("statistics");
        Tiles(result,new[]{"库内文档","分类","标签","检索次数"},new[]{Count(stats,"documents"),cats.Length,tags.Length,Count(stats,"searches")});
        if(Count(stats,"documents")==0){
            var blank=Box(result,32,"#E6F6F2");
            blank.Children.Add(Text("从第一份文档开始",21,teal,true,10));
            blank.Children.Add(Text("将 PDF 或 UTF-8 文本拖入窗口，或点击右上角的「添加文档」。",15,navy,false,6));
            blank.Children.Add(Text("每份文件最大 20 MB，本地完成分块与向量计算。",13,muted));
        }else{
            result.Children.Add(Text("文档库",17,navy,true,10));
            foreach(var doc in Rows(((Row)await api.Call("documents?page_size=4"))["items"])){
                var card=Box(result,14);
                card.Children.Add(Across(Text((string)doc["title"],15,navy,true),Btn("查看详情",()=>Edit(doc,null))));
                card.Children.Add(Text(doc["filename"]+"   ·   "+Label(cats,doc["category_id"]),13,muted));
            }
        }
        await win.Dispatcher.InvokeAsync(new Action(()=>{query.Focus();query.SelectAll();}));
    }
    void Pager(Row page,Func<int,Task> next){
        int p=Count(page,"page"),size=Count(page,"page_size"),n=Count(page,"total"),end=Math.Max(1,(n+size-1)/size);
        var prev=Btn("上一页",()=>next(p-1));prev.IsEnabled=p>1;
        var forward=Btn("下一页",()=>next(p+1));forward.IsEnabled=p<end;
        body.Children.Add(Across(Text("共 "+n+" 条    ·    第 "+p+" / "+end+" 页",13,muted),Line(prev,forward)));
    }
    void Bars(Panel panel,string title,Row counts){
        var col=Box(panel);col.Children.Add(Text(title,16,navy,true,13));
        int max=counts.Values.Select(x=>Convert.ToInt32(x)).DefaultIfEmpty(1).Max();
        foreach(var item in counts.OrderByDescending(k=>Convert.ToInt32(k.Value))){
            col.Children.Add(Across(Text(item.Key,13),Text(item.Value.ToString(),13,teal,true)));
            col.Children.Add(new ProgressBar{Height=6,Maximum=Math.Max(1,max),Value=Convert.ToInt32(item.Value),
                Margin=new Thickness(0,5,0,10),BorderThickness=new Thickness(0),Background=Color(edge),Foreground=Color(teal)});
        }
        if(counts.Count==0)col.Children.Add(Text("暂无记录",13,muted));
    }
    async Task Stats(int p){
        var data=(Row)await api.Call("statistics");var modes=(Row)data["by_mode"];
        var page=(Row)await api.Call("history?page="+p+"&page_size=10");
        Page(3);
        Tiles(body,new[]{"文档总数","检索次数","关键词检索","语义检索"},new[]{Count(data,"documents"),Count(data,"searches"),Count(modes,"keyword"),Count(modes,"semantic")});
        var bars=new UniformGrid{Columns=2};body.Children.Add(bars);
        Bars(bars,"分类分布",(Row)data["by_category"]);Bars(bars,"标签分布",(Row)data["by_tag"]);
        ((Border)bars.Children[0]).Margin=new Thickness(0,0,10,12);
        body.Children.Add(Text("检索历史",17,navy,true,10));
        foreach(var item in Rows(page["items"])){
            var row=Box(body,14);
            row.Children.Add(Across(Text((string)item["query"],15,navy,true),Btn("再次检索",async()=>{Page(0);await Search((string)item["query"]);})));
            row.Children.Add(Text(Time(item["searched_at"])+"    ·    "+((string)item["mode"]=="keyword"?"关键词":"语义")+"    ·    "+item["result_count"]+" 条    ·    "+Label(cats,item["category_id"],"全部分类"),13,muted));
        }
        Pager(page,Stats);
    }
}
