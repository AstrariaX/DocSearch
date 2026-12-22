using System;
using System.IO;
using System.Linq;
using System.Windows;
using System.Windows.Media;
using System.Windows.Input;
using System.Windows.Markup;
using System.Windows.Controls;
using System.Reflection;
using System.Threading;
using System.Threading.Tasks;
using System.Collections.Generic;
using Row=System.Collections.Generic.Dictionary<string,object>;

partial class Desktop {
    Window win;
    StackPanel body, side, actions;
    TextBlock status, heading, connection;
    Service api;
    bool working, testing;
    const string teal="#087C71", navy="#112F48", muted="#587187", red="#AF3A44", edge="#DFE7EE";
    readonly string[] tabs={"智能检索","我的文档","分类和标签","统计与历史"};
    readonly string[] glyphs={"\uE721","\uE8A5","\uE8EC","\uE9D9"};
    static Brush Color(string hex){return (Brush)new BrushConverter().ConvertFromString(hex);}
    T Get<T>(string name) where T:FrameworkElement {return (T)win.FindName(name);}
    static TextBlock Text(string s, int size=14,string color=navy,bool bold=false,int bottom=0){
        return new TextBlock {Text=s,TextWrapping=TextWrapping.Wrap,FontSize=size,Foreground=Color(color),
            FontWeight=bold?FontWeights.SemiBold:FontWeights.Normal,VerticalAlignment=VerticalAlignment.Center,Margin=new Thickness(0,0,0,bottom)};
    }
    static StackPanel Line(params UIElement[] elements) {
        var row=new StackPanel{Orientation=Orientation.Horizontal};
        foreach(var el in elements) row.Children.Add(el);
        return row;
    }
    static DockPanel Across(UIElement left,UIElement right) {
        var row=new DockPanel();
        DockPanel.SetDock(right,Dock.Right);row.Children.Add(right);row.Children.Add(left);return row;
    }
    static StackPanel Box(Panel host,int pad=20,string bg="White") {
        var s=new StackPanel();
        host.Children.Add(new Border {Background=Color(bg),BorderBrush=Color(edge),BorderThickness=new Thickness(1),
            CornerRadius=new CornerRadius(12),Padding=new Thickness(pad),Child=s,Margin=new Thickness(0,0,0,12)});
        return s;
    }
    static ComboBox Combo(IEnumerable<string> names,int width,int index=0) {
        return new ComboBox {ItemsSource=names.ToArray(),Width=width,SelectedIndex=index,Margin=new Thickness(0,0,10,0)};
    }
    Button Btn(string label, Func<Task> action,bool primary=false,bool danger=false) {
        var b=new Button{Content=label,Margin=new Thickness(7,0,0,0)};
        if(primary){ b.Background=Color(teal);b.Foreground=Brushes.White;b.BorderBrush=Color(teal);}
        if(danger) b.Foreground=Color(red);
        b.Click+=async delegate {await Run(action);};return b;
    }
    void Report(string s){status.Text=s;status.Foreground=Color(muted);}
    async Task Run(Func<Task> action) {
        if(working) return;
        working=true;
        foreach(var p in new[]{body,side,actions}) p.IsEnabled=false;
        Get<ProgressBar>("Busy").Visibility=Visibility.Visible;
        Report("正在处理…");
        try {await action(); if(status.Text=="正在处理…") Report("已就绪");}
        catch(Exception ex) {
            if(testing) throw;
            status.Text=ex is System.Net.Http.HttpRequestException ? "本地服务连接中断，请重新打开应用。" : ex.Message;
            status.Foreground=Color(red);
        } finally {
            working=false;Get<ProgressBar>("Busy").Visibility=Visibility.Hidden;
            foreach(var p in new[]{body,side,actions}) p.IsEnabled=true;
        }
    }
    void Page(int index,string title=null) {
        heading.Text=title??tabs[index];actions.Children.Clear();body.Children.Clear();side.Children.Clear();
        Get<ScrollViewer>("Scroll").ScrollToTop();
        for(int i=0;i<tabs.Length;i++) {
            int ix=i;
            var b=Btn(tabs[i],()=>Show(ix));
            var symbol=Text(glyphs[i],17,i==index?"#63E8CD":"#A9C1D3");symbol.FontFamily=new FontFamily("Segoe MDL2 Assets");
            b.Content=Line(symbol,Text("    "+tabs[i],15,"White",i==index));
            b.HorizontalContentAlignment=HorizontalAlignment.Left;
            b.Margin=new Thickness(0,0,0,8);b.Padding=new Thickness(17,13,8,13);
            b.Background=Color(i==index?"#24516A":navy);b.BorderBrush=b.Background;
            side.Children.Add(b);
        }
        if(index==0 || index==1) actions.Children.Add(Btn("＋  添加文档",Pick,true));
    }
    async Task Show(int ix) {
        await Labels();
        Page(ix);
        switch(ix){case 0:await Search();break;case 1:await Docs(1);break;
            case 2:Dictionaries();break;case 3:await Stats(1);break;}
    }
    async Task Boot(){
        if(api!=null)api.Dispose();
        api=new Service();connection.Text="●  正在连接";
        body.Children.Clear();actions.Children.Clear();
        var panel=Box(body,32);
        panel.Children.Add(Text("正在准备本地文档库",20,navy,true,12));
        panel.Children.Add(Text("连接完成后即可开始检索。首次启动 Docker 可能需要一些时间。",14,muted));
        try {
            await api.Start(Report,testing);
            connection.Text=testing?"●  独立测试库":"●  本地库已连接";
            await Show(0);Report("已就绪");
        }catch {
            heading.Text="连接未完成";connection.Text="●  未连接";body.Children.Clear();
            Box(body).Children.Add(Text("请查看底部提示，确认 Docker Desktop 可用后重试。",15));
            actions.Children.Add(Btn("重新连接",Boot,true));throw;
        }
    }
    void Setup(bool test) {
        testing=test;
        using(var stream=Assembly.GetExecutingAssembly().GetManifestResourceStream("shell.xaml"))
            win=(Window)XamlReader.Load(stream);
        body=Get<StackPanel>("Body");side=Get<StackPanel>("Side");actions=Get<StackPanel>("Actions");
        status=Get<TextBlock>("Status");connection=Get<TextBlock>("Connection");heading=Get<TextBlock>("Heading");
        win.Width=Math.Min(win.Width,SystemParameters.WorkArea.Width-20);
        win.Height=Math.Min(win.Height,SystemParameters.WorkArea.Height-20);
        win.AllowDrop=true;
        win.Drop+=async (s,e)=>{
            if(!working && side.Children.Count>0 && e.Data.GetDataPresent(DataFormats.FileDrop)) {
                var files=(string[])e.Data.GetData(DataFormats.FileDrop);
                await Run(async ()=>{if(files.Length!=1)throw new Exception("请一次拖入一份 PDF 或 TXT 文件。");await Edit(null,files[0]);});
            }
        };
        win.Closed+=delegate{if(api!=null)api.Dispose();};
    }
    [STAThread]
    public static int Main(string[] args){
        bool test=args.Contains("--verify");
        bool check=args.Contains("--check");
        bool first;
        using(var mutex=new Mutex(true,"Local\\DocSearchTeamBeta21"+(test?"Test":""),out first)){
            if(!first){if(!test) MessageBox.Show("DocSearch 已在运行，请从任务栏打开。","DocSearch");return 0;}
            try{
                var app=new Application();var ui=new Desktop();ui.Setup(test);
                if(test||check)return ui.Check(app);
                ui.win.Loaded+=async delegate{await ui.Run(ui.Boot);};
                return app.Run(ui.win);
            }catch(Exception e){
                if(test||check)File.WriteAllText("verify.log",e.ToString());else MessageBox.Show(e.Message,"DocSearch");
                return 1;
            }
        }
    }
}
