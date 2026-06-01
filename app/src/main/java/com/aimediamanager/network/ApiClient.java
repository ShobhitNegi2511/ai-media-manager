package com.aimediamanager.network;

import android.content.Context;
import com.aimediamanager.utils.Prefs;
import com.google.gson.Gson;
import com.google.gson.GsonBuilder;
import okhttp3.OkHttpClient;
import okhttp3.logging.HttpLoggingInterceptor;
import retrofit2.Retrofit;
import retrofit2.converter.gson.GsonConverterFactory;
import java.util.concurrent.TimeUnit;

public class ApiClient {

    private static ApiClient instance;
    private final ApiService apiService;
    private String currentBaseUrl = "";

    private ApiClient(String baseUrl) {
        this.currentBaseUrl = baseUrl;

        HttpLoggingInterceptor logging = new HttpLoggingInterceptor();
        logging.setLevel(HttpLoggingInterceptor.Level.BODY);

        OkHttpClient client = new OkHttpClient.Builder()
                .connectTimeout(30, TimeUnit.SECONDS)
                .readTimeout(60, TimeUnit.SECONDS)
                .writeTimeout(30, TimeUnit.SECONDS)
                .addInterceptor(logging)
                .build();

        Gson gson = new GsonBuilder().setLenient().create();

        Retrofit retrofit = new Retrofit.Builder()
                .baseUrl(baseUrl)
                .client(client)
                .addConverterFactory(GsonConverterFactory.create(gson))
                .build();

        apiService = retrofit.create(ApiService.class);
    }

    /** Standard 2-arg init used by most of the app. */
    public static synchronized void init(String ip, int port) {
        String url = "http://" + ip + ":" + port + "/";
        if (instance == null || !instance.currentBaseUrl.equals(url)) {
            instance = new ApiClient(url);
        }
    }

    /**
     * 3-arg overload used by TopicsActivity (Context is accepted but not needed –
     * kept so the call site compiles without changes).
     */
    public static synchronized void init(Context context, String ip, int port) {
        init(ip, port);
    }

    public static synchronized void initIfNeeded(Context context) {
        if (instance == null) {
            Prefs prefs = new Prefs(context);
            init(prefs.getServerIp(), prefs.getServerPort());
        }
    }

    public static ApiClient getInstance() {
        if (instance == null) {
            throw new IllegalStateException("ApiClient not initialised. Call ApiClient.init() first.");
        }
        return instance;
    }

    public ApiService api() {
        return apiService;
    }
}
