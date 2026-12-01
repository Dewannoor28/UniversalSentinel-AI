package org.universalsentinel.mobile;
import java.io.*;
import java.nio.charset.StandardCharsets;
import java.security.MessageDigest;
import java.util.*;
import java.util.zip.*;

/** Local, bounded static review. Never extracts, executes, or sends contents. */
public final class LocalScanner {
    public static final long LIMIT=100L*1024*1024;
    public static final String EICAR_SHA="275a021bbfb6489e54d471899f7dbd1663fc695ec2fe2a2c4538aabf651fd0f8e";
    public static Map<String,String> readHashes(InputStream in) throws IOException {
        Map<String,String> out=new HashMap<>();
        try(BufferedReader r=new BufferedReader(new InputStreamReader(in,StandardCharsets.UTF_8))) {
            String s; int lines=0;
            while((s=r.readLine())!=null){ if(++lines>200000)throw new IOException("Hash list limit exceeded"); s=s.trim(); if(s.isEmpty()||s.startsWith("#"))continue; String[] parts=s.split("\\s+",2); if(parts[0].matches("[0-9a-fA-F]{64}"))out.put(parts[0].toLowerCase(Locale.ROOT),parts.length==2?parts[1]:"Imported signature"); }
        } return out;
    }
    public static final class Result {
        public String hash="", verdict="No indicators (limited scan)"; public final List<String> evidence=new ArrayList<>(); public boolean incomplete=false;
        public String text(){ return verdict+"\nSHA-256: "+(hash.isEmpty()?"unavailable":hash)+"\n"+String.join("\n",evidence)+(incomplete?"\nCoverage: incomplete":""); }
    }
    public static Result scan(File f,Map<String,String> hashes){
        Result r=new Result(); boolean review=false,match=false,test=false;
        try {
            if(!f.isFile()||f.length()>LIMIT)throw new IOException("File inaccessible or over 100 MiB");
            MessageDigest md=MessageDigest.getInstance("SHA-256"); byte[] buf=new byte[65536]; long total=0; int n; byte[] header=new byte[4];
            try(InputStream in=new FileInputStream(f)){ while((n=in.read(buf))!=-1){if(total==0&&n>=4)System.arraycopy(buf,0,header,0,4); total+=n;if(total>LIMIT)throw new IOException("File size limit");md.update(buf,0,n);} }
            StringBuilder h=new StringBuilder(); for(byte b:md.digest())h.append(String.format(Locale.ROOT,"%02x",b&255)); r.hash=h.toString();
            if(r.hash.equals(EICAR_SHA)){test=true;r.evidence.add("Standard antivirus test-file signature (not real malware)");}
            else if(hashes.containsKey(r.hash)){match=true;r.evidence.add("Imported hash match: "+hashes.get(r.hash));}
            if(header[0]=='P'&&header[1]=='K'){
                try(ZipFile z=new ZipFile(f)){
                    Enumeration<? extends ZipEntry> entries=z.entries(); int count=0, configs=0; long budget=0;
                    while(entries.hasMoreElements()){
                        ZipEntry e=entries.nextElement(); if(++count>20000){r.incomplete=true;r.evidence.add("Archive entry cap reached");break;} String name=e.getName().toLowerCase(Locale.ROOT);
                        if(name.startsWith("/")||name.contains("../")){review=true;r.evidence.add("Unusual archive path: "+e.getName());}
                        if(!e.isDirectory()&&(name.endsWith(".json")||name.endsWith(".xml")||name.endsWith(".conf")||name.endsWith(".ini")||name.endsWith(".txt")||name.endsWith(".js")||name.endsWith(".sh"))){
                            if(++configs>150||e.getSize()<0||e.getSize()>65536||budget+e.getSize()>2L*1024*1024){r.incomplete=true;continue;}
                            try(InputStream in=z.getInputStream(e)){ByteArrayOutputStream o=new ByteArrayOutputStream();int read;while((read=in.read(buf,0,Math.min(buf.length,65537-o.size())))>0){o.write(buf,0,read);if(o.size()>65536)break;}budget+=o.size();if(o.size()>65536){r.incomplete=true;continue;}String s=new String(o.toByteArray(),StandardCharsets.UTF_8);if(s.contains("DexClassLoader")||s.contains("WriteProcessMemory")||s.contains("UNIVERSALSENTINEL_HARMLESS_TEST_MARKER")){review=true;r.evidence.add("Static review indicator in "+e.getName()+" (not proof of malware)");}}
                        }
                        if(r.evidence.size()>30){r.incomplete=true;break;}
                    }
                    r.evidence.add("ZIP entries inspected: "+count+"; selected text configs: "+Math.min(configs,150));
                }
            }
        } catch(Exception e){r.incomplete=true;r.evidence.add("Scan error: "+e.getMessage());}
        r.verdict=match?"Signature match (verify source)":test?"Test indicator":review?"Review indicator":r.incomplete?"Incomplete":"No indicators (limited scan)";
        return r;
    }
}
