package org.dragonhydra.footballlive;
import android.content.Context;
import android.database.Cursor;
import android.database.sqlite.*;
import android.content.ContentValues;
import java.io.*;
import java.util.Arrays;
import java.util.zip.*;
import org.json.JSONObject;

/** App-private portable snapshot. Small ordered chunks fit Android CursorWindow limits. */
final class RuntimeStorage extends SQLiteOpenHelper {
    RuntimeStorage(Context context){super(context,"living-cache.db",null,1);}
    public void onCreate(SQLiteDatabase db){db.execSQL("CREATE TABLE snapshot(part INTEGER PRIMARY KEY, payload BLOB NOT NULL)");}
    public void onUpgrade(SQLiteDatabase db,int old,int next){throw new IllegalStateException("Unsupported cache schema");}
    JSONObject read() throws Exception{
        ByteArrayOutputStream bytes=new ByteArrayOutputStream();
        try(Cursor c=getReadableDatabase().rawQuery("SELECT payload FROM snapshot ORDER BY part",null)){
            while(c.moveToNext()){byte[] block=c.getBlob(0);if(bytes.size()+block.length>16000000)throw new IOException("Cache limit");bytes.write(block);}
        }
        if(bytes.size()==0)return null;
        try(InputStream in=new GZIPInputStream(new ByteArrayInputStream(bytes.toByteArray()))){return new JSONObject(MatchCentre.text(in,16000000));}
    }
    void write(JSONObject snapshot) throws Exception{
        ByteArrayOutputStream bytes=new ByteArrayOutputStream();
        try(GZIPOutputStream gz=new GZIPOutputStream(bytes)){gz.write(snapshot.toString().getBytes("UTF-8"));}
        byte[] data=bytes.toByteArray();SQLiteDatabase db=getWritableDatabase();db.beginTransaction();
        try{db.delete("snapshot",null,null);
            for(int i=0;i<data.length;i+=131072){ContentValues v=new ContentValues();v.put("part",i/131072);
                v.put("payload",Arrays.copyOfRange(data,i,Math.min(i+131072,data.length)));db.insertOrThrow("snapshot",null,v);}
            db.setTransactionSuccessful();
        }finally{db.endTransaction();}
    }
    String health(boolean deep){
        try{SQLiteDatabase db=getReadableDatabase();if(deep&&!db.isDatabaseIntegrityOk())return "FAILED";
            try(Cursor c=db.rawQuery("SELECT 1 FROM snapshot LIMIT 1",null)){if(!c.moveToFirst())return "STALE";}
            return db.isReadOnly()?"DEGRADED":"READY";
        }catch(RuntimeException err){return "FAILED";}
    }
}
