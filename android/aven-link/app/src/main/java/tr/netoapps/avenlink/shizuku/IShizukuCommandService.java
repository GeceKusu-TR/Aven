package tr.netoapps.avenlink.shizuku;

import android.os.Binder;
import android.os.IBinder;
import android.os.IInterface;
import android.os.Parcel;
import android.os.RemoteException;

public interface IShizukuCommandService extends IInterface {
    String runCommand(String commandId) throws RemoteException;

    abstract class Stub extends Binder implements IShizukuCommandService {
        private static final String DESCRIPTOR = "tr.netoapps.avenlink.shizuku.IShizukuCommandService";
        private static final int TRANSACTION_RUN_COMMAND = IBinder.FIRST_CALL_TRANSACTION + 1;
        private static final int TRANSACTION_DESTROY = 16777114;

        protected Stub() {
            attachInterface(this, DESCRIPTOR);
        }

        public static IShizukuCommandService asInterface(IBinder binder) {
            if (binder == null) return null;
            IInterface local = binder.queryLocalInterface(DESCRIPTOR);
            if (local instanceof IShizukuCommandService) return (IShizukuCommandService) local;
            return new Proxy(binder);
        }

        @Override
        public IBinder asBinder() {
            return this;
        }

        @Override
        protected boolean onTransact(int code, Parcel data, Parcel reply, int flags)
                throws RemoteException {
            if (code == INTERFACE_TRANSACTION) {
                if (reply != null) reply.writeString(DESCRIPTOR);
                return true;
            }
            if (code == 1 || code == TRANSACTION_DESTROY) {
                destroy();
                if (reply != null) reply.writeNoException();
                return true;
            }
            if (code == TRANSACTION_RUN_COMMAND) {
                data.enforceInterface(DESCRIPTOR);
                String result = runCommand(data.readString());
                reply.writeNoException();
                reply.writeString(result);
                return true;
            }
            return super.onTransact(code, data, reply, flags);
        }

        protected void destroy() {
            System.exit(0);
        }

        private static final class Proxy implements IShizukuCommandService {
            private final IBinder binder;

            Proxy(IBinder binder) {
                this.binder = binder;
            }

            @Override
            public String runCommand(String commandId) throws RemoteException {
                Parcel data = Parcel.obtain();
                Parcel reply = Parcel.obtain();
                try {
                    data.writeInterfaceToken(DESCRIPTOR);
                    data.writeString(commandId);
                    binder.transact(TRANSACTION_RUN_COMMAND, data, reply, 0);
                    reply.readException();
                    return reply.readString();
                } finally {
                    data.recycle();
                    reply.recycle();
                }
            }

            @Override
            public IBinder asBinder() {
                return binder;
            }
        }
    }
}
