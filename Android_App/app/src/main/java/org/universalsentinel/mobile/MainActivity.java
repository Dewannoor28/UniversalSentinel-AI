package org.universalsentinel.mobile;
import android.app.*;
import android.os.*;
import android.content.*;
import android.content.pm.*;
import android.net.Uri;
import android.graphics.Color;
import android.graphics.Typeface;
import android.graphics.drawable.GradientDrawable;
import android.view.*;
import android.widget.*;
import java.io.*;
import java.util.*;
import java.nio.charset.StandardCharsets;
import java.util.concurrent.*;

public class MainActivity extends Activity {
    private final ExecutorService worker=Executors.newSingleThreadExecutor();
    private TextView status,log; private ProgressBar progress; private Button apps,files,hash,export; private volatile boolean busy=false, cancel=false;
    private final StringBuilder report=new StringBuilder(); private final Map<String,String> hashes=new HashMap<>();
    private static final int FILE=11,HASH=12,EXPORT=13;
    private int bg,fg,panel,line,muted; private boolean dark,bn; private Button theme,language;
    private String tr(String en,String bangla){return bn?bangla:en;}
    @Override public void onCreate(Bundle b){super.onCreate(b);android.content.SharedPreferences prefs=getPreferences(MODE_PRIVATE);dark=prefs.getBoolean("dark",false);bn=prefs.getBoolean("bn",false);render();}
    private void switchUi(boolean lang){if(busy)return;if(lang)bn=!bn;else dark=!dark;getPreferences(MODE_PRIVATE).edit().putBoolean("dark",dark).putBoolean("bn",bn).apply();render();}
    private void render(){
        bg=dark?0xff101010:Color.WHITE;fg=dark?0xfff5f5f5:0xff141414;panel=dark?0xff222222:0xfff4f4f4;line=dark?0xff414141:0xffd5d5d5;muted=dark?0xffbbbbbb:0xff5d5d5d;
        getWindow().setStatusBarColor(bg);getWindow().setNavigationBarColor(bg);getWindow().getDecorView().setSystemUiVisibility(dark?0:View.SYSTEM_UI_FLAG_LIGHT_STATUS_BAR|(Build.VERSION.SDK_INT>=26?View.SYSTEM_UI_FLAG_LIGHT_NAVIGATION_BAR:0));
        ScrollView screen=new ScrollView(this);screen.setFillViewport(true);screen.setBackgroundColor(bg);LinearLayout base=new LinearLayout(this);base.setOrientation(1);base.setPadding(dp(22),dp(20),dp(22),dp(20));base.setBackgroundColor(bg);screen.addView(base);setContentView(screen);
        if(Build.VERSION.SDK_INT>=23)screen.setOnApplyWindowInsetsListener((v,insets)->{base.setPadding(dp(22)+insets.getSystemWindowInsetLeft(),dp(20)+insets.getSystemWindowInsetTop(),dp(22)+insets.getSystemWindowInsetRight(),dp(20)+insets.getSystemWindowInsetBottom());return insets;});
        TextView title=text("UniversalSentinel",28);title.setTypeface(null,Typeface.BOLD);base.addView(title);TextView sub=text(tr("Mobile security / v8","মোবাইল নিরাপত্তা / v8"),14);sub.setTextColor(muted);base.addView(sub);
        LinearLayout controls=new LinearLayout(this);controls.setOrientation(0);base.addView(controls);theme=small(controls,tr(dark?"Light mode":"Dark mode",dark?"সাদা থিম":"কালো থিম"),()->switchUi(false));language=small(controls,"English / বাংলা",()->switchUi(true));
        TextView note=text(tr("Offline static scan. No uploads or deletion. Trained AI is available through desktop USB mode.","অফলাইন স্ট্যাটিক স্ক্যান। আপলোড বা ফাইল মুছবে না। প্রশিক্ষিত AI ডেস্কটপ USB মোডে পাওয়া যাবে।"),14);note.setTextColor(muted);base.addView(note);
        TextView section=text(tr("Scan & tools","স্ক্যান ও টুলস"),18);section.setTypeface(null,Typeface.BOLD);base.addView(section);
        apps=button(base,tr("Scan installed apps","ইনস্টল করা অ্যাপ স্ক্যান"),()->new AlertDialog.Builder(this).setTitle(tr("Authorized device only","শুধু অনুমোদিত ডিভাইস")).setMessage(tr("Read accessible APKs on this phone, including system and no-launcher apps? Private app data is not accessed.","সিস্টেম ও লঞ্চারবিহীন অ্যাপসহ এই ফোনের অনুমোদিত APK পড়বেন? ব্যক্তিগত অ্যাপ ডেটা পড়া হবে না।")).setNegativeButton(tr("Cancel","বাতিল"),null).setPositiveButton(tr("Scan","স্ক্যান"),(d,w)->scanApps()).show(),true);
        files=button(base,tr("Scan selected file / APK","নির্বাচিত ফাইল / APK স্ক্যান"),()->pick(FILE),false);hash=button(base,tr("Import trusted SHA-256 list","বিশ্বস্ত SHA-256 তালিকা যোগ"),()->pick(HASH),false);export=button(base,tr("Export local report","রিপোর্ট সংরক্ষণ"),()->{Intent i=new Intent(Intent.ACTION_CREATE_DOCUMENT).setType("text/plain").addCategory(Intent.CATEGORY_OPENABLE).putExtra(Intent.EXTRA_TITLE,"UniversalSentinel_mobile_report.txt");startActivityForResult(i,EXPORT);},false);
        button(base,tr("Stop scan","স্ক্যান বন্ধ"),()->{if(busy){cancel=true;status.setText(tr("Stopping after current file…","বর্তমান ফাইলের পর বন্ধ হচ্ছে…"));}},false);
        status=text(tr("Ready • imported hash entries: ","প্রস্তুত • আমদানি করা হ্যাশ: ")+hashes.size(),14);base.addView(status);progress=new ProgressBar(this,null,android.R.attr.progressBarStyleHorizontal);progress.setIndeterminate(true);progress.setIndeterminateTintList(android.content.res.ColorStateList.valueOf(fg));progress.setVisibility(View.GONE);base.addView(progress);
        TextView heading=text(tr("Scan results","স্ক্যানের ফলাফল"),18);heading.setTypeface(null,Typeface.BOLD);base.addView(heading);log=text(report.length()==0?tr("Results appear here. No indicators is not a safety guarantee.","এখানে ফলাফল দেখা যাবে। কোনো সংকেত না পাওয়া নিরাপত্তার নিশ্চয়তা নয়।"):report.substring(Math.max(0,report.length()-32000)),13);log.setTextIsSelectable(true);log.setPadding(dp(14),dp(14),dp(14),dp(14));log.setBackground(shape(panel,line));log.setMinHeight(dp(145));base.addView(log,new LinearLayout.LayoutParams(-1,-2));
    }
    int dp(int x){return Math.round(x*getResources().getDisplayMetrics().density);} TextView text(String s,int n){TextView t=new TextView(this);t.setText(s);t.setTextSize(n);t.setTextColor(fg);t.setPadding(0,dp(6),0,dp(6));return t;}
    GradientDrawable shape(int fill,int stroke){GradientDrawable g=new GradientDrawable();g.setColor(fill);g.setStroke(dp(1),stroke);g.setCornerRadius(dp(8));return g;}
    Button make(String label,Runnable fn,boolean primary){Button b=new Button(this);b.setAllCaps(false);b.setText(label);b.setTextSize(14);b.setTextColor(primary?bg:fg);b.setBackground(shape(primary?fg:panel,primary?fg:line));b.setPadding(dp(10),dp(6),dp(10),dp(6));b.setOnClickListener(v->fn.run());return b;}
    Button button(LinearLayout parent,String label,Runnable fn,boolean primary){Button b=make(label,fn,primary);LinearLayout.LayoutParams p=new LinearLayout.LayoutParams(-1,-2);p.setMargins(0,dp(4),0,dp(4));b.setMinHeight(dp(48));parent.addView(b,p);return b;}
    Button small(LinearLayout parent,String label,Runnable fn){Button b=make(label,fn,false);LinearLayout.LayoutParams p=new LinearLayout.LayoutParams(0,-2,1);p.setMargins(0,dp(4),dp(5),dp(8));b.setMinHeight(dp(44));parent.addView(b,p);return b;}
    private void pick(int request){if(busy)return;Intent i=new Intent(Intent.ACTION_OPEN_DOCUMENT).setType("*/*").addCategory(Intent.CATEGORY_OPENABLE);startActivityForResult(i,request);}
    private void start(String label,Runnable job){if(busy)return;busy=true;cancel=false;report.setLength(0);log.setText("");status.setText(label);progress.setVisibility(View.VISIBLE);setButtons(false);worker.submit(()->{try{job.run();}catch(Exception e){append("Incomplete: "+e);}finally{runOnUiThread(()->{busy=false;progress.setVisibility(View.GONE);status.setText(cancel?tr("Stopped • partial report","বন্ধ • আংশিক রিপোর্ট"):tr("Finished • review coverage","সম্পন্ন • কভারেজ যাচাই করুন"));setButtons(true);log.setText(report.substring(Math.max(0,report.length()-32000)));});}});}
    private void setButtons(boolean enabled){apps.setEnabled(enabled);files.setEnabled(enabled);hash.setEnabled(enabled);export.setEnabled(enabled);theme.setEnabled(enabled);language.setEnabled(enabled);}
    private void append(String line){report.append(line).append("\n\n"); final String s=report.substring(Math.max(0,report.length()-32000));runOnUiThread(()->log.setText(s));}
    private void scanApps(){start(tr("Enumerating installed apps…","ইনস্টল করা অ্যাপ গণনা হচ্ছে…"),()->{PackageManager pm=getPackageManager();List<ApplicationInfo> list=pm.getInstalledApplications(0);list.sort(Comparator.comparing(a->a.packageName));int i=0,scanned=0,unread=0;append("Visible packages: "+list.size()+" • user/profile and OS restrictions apply. No-launcher is not proof of malware.");for(ApplicationInfo a:list){if(cancel)break;int j=++i;runOnUiThread(()->status.setText(tr("Package ","প্যাকেজ ")+j+" / "+list.size()));boolean sys=(a.flags&ApplicationInfo.FLAG_SYSTEM)!=0;boolean noLaunch=pm.getLaunchIntentForPackage(a.packageName)==null;List<String> paths=new ArrayList<>();if(a.publicSourceDir!=null)paths.add(a.publicSourceDir);if(a.splitPublicSourceDirs!=null)paths.addAll(Arrays.asList(a.splitPublicSourceDirs));StringBuilder row=new StringBuilder(a.packageName).append(sys?" • SYSTEM":" • USER").append(noLaunch?" • NO-LAUNCHER / hidden candidate":"");if(paths.isEmpty()){unread++;row.append("\nIncomplete: no readable APK path");}for(String p:paths){if(cancel)break;LocalScanner.Result r=LocalScanner.scan(new File(p),hashes);if(r.incomplete)unread++;scanned++;row.append("\n").append(new File(p).getName()).append("\n").append(r.text());}append(row.toString());}append("APK attempts: "+scanned+" • incomplete: "+unread+" • "+(cancel?"PARTIAL":"finished visible inventory"));});}
    @Override protected void onActivityResult(int request,int result,Intent data){super.onActivityResult(request,result,data);if(result!=RESULT_OK||data==null||data.getData()==null)return;Uri uri=data.getData();
        if(request==EXPORT){try(OutputStream out=getContentResolver().openOutputStream(uri)){if(out==null)throw new IOException("No output stream");out.write(report.toString().getBytes(StandardCharsets.UTF_8));status.setText(tr("Report exported","রিপোর্ট সংরক্ষিত"));}catch(Exception e){status.setText("Export failed: "+e.getMessage());}return;}
        if(request==HASH){if(busy)return;busy=true;setButtons(false);worker.submit(()->{try(InputStream in=getContentResolver().openInputStream(uri)){if(in==null)throw new IOException("No stream");Map<String,String> loaded=LocalScanner.readHashes(in);hashes.clear();hashes.putAll(loaded);runOnUiThread(()->status.setText(tr("Imported ","আমদানি: ")+loaded.size()+tr(" hash entries (current session)"," হ্যাশ (বর্তমান সেশন)")));}catch(Exception e){runOnUiThread(()->status.setText("Import failed: "+e.getMessage()));}finally{runOnUiThread(()->{busy=false;setButtons(true);});}});return;}
        if(request==FILE){start(tr("Reading selected file…","নির্বাচিত ফাইল পড়া হচ্ছে…"),()->{File temp=null;try{temp=File.createTempFile("scan-",".bin",getCacheDir());try(InputStream in=getContentResolver().openInputStream(uri);OutputStream out=new FileOutputStream(temp)){if(in==null)throw new IOException("No input stream");byte[] buf=new byte[65536];int n;long bytes=0;while((n=in.read(buf))!=-1){if(cancel)throw new IOException("Cancelled");bytes+=n;if(bytes>LocalScanner.LIMIT)throw new IOException("File exceeds 100 MiB limit");out.write(buf,0,n);}}append("Selected file\n"+LocalScanner.scan(temp,hashes).text());}catch(Exception e){append("Incomplete: "+e.getMessage());}finally{if(temp!=null)temp.delete();}});}
    }
    @Override protected void onDestroy(){cancel=true;worker.shutdownNow();super.onDestroy();}
}
