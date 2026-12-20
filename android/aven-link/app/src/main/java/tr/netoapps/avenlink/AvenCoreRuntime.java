package tr.netoapps.avenlink;

import android.content.Context;

import com.chaquo.python.PyObject;
import com.chaquo.python.Python;
import com.chaquo.python.android.AndroidPlatform;

import java.nio.file.Path;

/** Starts the bundled Python Core inside the Aven app process. */
public final class AvenCoreRuntime {
    private AvenCoreRuntime() {
    }

    public static String start(Context context, Path coreRoot, Path home) {
        if (!Python.isStarted()) {
            Python.start(new AndroidPlatform(context.getApplicationContext()));
        }
        PyObject runtime = Python.getInstance().getModule("aven_android");
        return runtime.callAttr(
                "start_server",
                coreRoot.toAbsolutePath().toString(),
                home.toAbsolutePath().toString()
        ).toString();
    }

    public static String stop(Context context) {
        if (!Python.isStarted()) {
            return "Aven Core çalışmıyor.";
        }
        PyObject runtime = Python.getInstance().getModule("aven_android");
        return runtime.callAttr("stop_server").toString();
    }
}
