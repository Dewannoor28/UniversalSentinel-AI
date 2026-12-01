import org.universalsentinel.mobile.LocalScanner;
import java.io.*;import java.nio.file.*;import java.util.*;import java.util.zip.*;
public class TestLocal {public static void main(String[] args)throws Exception{
 File d=Files.createTempDirectory("sentinel_test").toFile();File f=new File(d,"normal.txt");Files.writeString(f.toPath(),"hello");var a=LocalScanner.scan(f,Map.of());if(!a.verdict.startsWith("No indicators")||a.hash.length()!=64)throw new AssertionError(a.text());
 var b=LocalScanner.scan(f,Map.of(a.hash,"Synthetic test"));if(!b.verdict.startsWith("Signature match"))throw new AssertionError(b.text());
 File z=new File(d,"fixture.apk");try(ZipOutputStream o=new ZipOutputStream(new FileOutputStream(z))){o.putNextEntry(new ZipEntry("assets/config.txt"));o.write("UNIVERSALSENTINEL_HARMLESS_TEST_MARKER".getBytes());o.closeEntry();}
 var c=LocalScanner.scan(z,Map.of());if(!c.verdict.startsWith("Review"))throw new AssertionError(c.text());
 File broken=new File(d,"broken.apk");Files.write(broken.toPath(),new byte[]{80,75,3,4});if(!LocalScanner.scan(broken,Map.of()).incomplete)throw new AssertionError();
 Map<String,String> hashes=LocalScanner.readHashes(new ByteArrayInputStream((a.hash+" benign synthetic\nnot a hash").getBytes()));if(hashes.size()!=1)throw new AssertionError();
 System.out.println("5 mobile pure Java checks passed");
 }}
