package org.dragonhydra.footballlive;
import android.content.Context;
import android.net.*;
import javax.net.ssl.*;
import java.security.*;
import java.security.cert.*;
import java.util.Locale;

final class RuntimeNetwork {
    static String state(Context app){
        ConnectivityManager cm=(ConnectivityManager)app.getSystemService(Context.CONNECTIVITY_SERVICE);
        Network n=cm.getActiveNetwork();if(n==null)return "OFFLINE";
        NetworkCapabilities caps=cm.getNetworkCapabilities(n);
        return caps!=null&&caps.hasCapability(NetworkCapabilities.NET_CAPABILITY_INTERNET)?"READY":"DEGRADED";
    }
    // Explicitly pinned private companion certificate. HTTPS hostname checks stay enabled.
    static void pin(HttpsURLConnection connection,String hex) throws GeneralSecurityException{
        if(!hex.matches("[0-9a-f]{64}"))throw new CertificateException("Invalid certificate pin");
        TrustManager[] trust={new X509TrustManager(){
            public X509Certificate[] getAcceptedIssuers(){return new X509Certificate[0];}
            public void checkClientTrusted(X509Certificate[] cert,String auth)throws CertificateException{throw new CertificateException();}
            public void checkServerTrusted(X509Certificate[] chain,String auth)throws CertificateException{
                if(chain==null||chain.length==0)throw new CertificateException();chain[0].checkValidity();
                try{byte[] hash=MessageDigest.getInstance("SHA-256").digest(chain[0].getEncoded());StringBuilder s=new StringBuilder();
                    for(byte b:hash)s.append(String.format(Locale.ROOT,"%02x",b));
                    if(!MessageDigest.isEqual(s.toString().getBytes("US-ASCII"),hex.getBytes("US-ASCII")))throw new CertificateException("Certificate mismatch");
                }catch(java.io.IOException|NoSuchAlgorithmException err){throw new CertificateException(err);}
            }
        }};
        SSLContext ctx=SSLContext.getInstance("TLS");ctx.init(null,trust,null);connection.setSSLSocketFactory(ctx.getSocketFactory());
    }
}
