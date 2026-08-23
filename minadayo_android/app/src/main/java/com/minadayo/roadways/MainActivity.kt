package com.minadayo.roadways

import android.Manifest
import android.annotation.SuppressLint
import android.content.Context
import android.content.Intent
import android.content.pm.PackageManager
import android.graphics.Bitmap
import android.net.Uri
import android.os.Build
import android.os.Bundle
import android.os.Handler
import android.os.Looper
import android.os.VibrationEffect
import android.os.Vibrator
import android.os.VibratorManager
import android.provider.MediaStore
import android.view.View
import android.view.ViewGroup
import android.webkit.*
import android.widget.FrameLayout
import android.widget.Toast
import androidx.activity.ComponentActivity
import androidx.activity.OnBackPressedCallback
import androidx.activity.result.contract.ActivityResultContracts
import androidx.core.content.ContextCompat
import androidx.core.view.WindowCompat
import androidx.webkit.WebViewAssetLoader
import java.io.ByteArrayInputStream

class MainActivity : ComponentActivity() {

    private lateinit var webView: WebView
    private var fileUploadCallback: ValueCallback<Array<Uri>>? = null
    private var doubleBackToExitPressedOnce = false

    // Activity Result Launcher for File & Camera Chooser
    private val fileChooserLauncher = registerForActivityResult(
        ActivityResultContracts.StartActivityForResult()
    ) { result ->
        if (fileUploadCallback == null) return@registerForActivityResult

        val uris = WebChromeClient.FileChooserParams.parseResult(result.resultCode, result.data)
        fileUploadCallback?.onReceiveValue(uris)
        fileUploadCallback = null
    }

    private val permissionLauncher = registerForActivityResult(
        ActivityResultContracts.RequestMultiplePermissions()
    ) { _ -> }

    @SuppressLint("SetJavaScriptEnabled")
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)

        // Edge-to-edge styling
        WindowCompat.setDecorFitsSystemWindows(window, false)
        window.statusBarColor = android.graphics.Color.parseColor("#0B1120")
        window.navigationBarColor = android.graphics.Color.parseColor("#0B1120")

        requestAppPermissions()

        val rootLayout = FrameLayout(this).apply {
            layoutParams = ViewGroup.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT,
                ViewGroup.LayoutParams.MATCH_PARENT
            )
            setBackgroundColor(android.graphics.Color.parseColor("#0B1120"))
        }

        webView = WebView(this).apply {
            layoutParams = ViewGroup.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT,
                ViewGroup.LayoutParams.MATCH_PARENT
            )
            setBackgroundColor(android.graphics.Color.parseColor("#0B1120"))
        }
        rootLayout.addView(webView)
        setContentView(rootLayout)

        setupWebView()

        // Handle deep link if app launched via OAuth callback
        handleDeepLink(intent)

        // Handle hardware back press & gesture
        onBackPressedDispatcher.addCallback(this, object : OnBackPressedCallback(true) {
            override fun handleOnBackPressed() {
                webView.evaluateJavascript("window.handleAndroidBack ? window.handleAndroidBack() : false;") { result ->
                    val handled = result == "true" || result == "\"true\""
                    if (!handled) {
                        if (webView.canGoBack()) {
                            webView.goBack()
                        } else {
                            if (doubleBackToExitPressedOnce) {
                                finish()
                            } else {
                                doubleBackToExitPressedOnce = true
                                Toast.makeText(this@MainActivity, "Press back again to exit", Toast.LENGTH_SHORT).show()
                                Handler(Looper.getMainLooper()).postDelayed({
                                    doubleBackToExitPressedOnce = false
                                }, 2000)
                            }
                        }
                    }
                }
            }
        })
    }

    override fun onNewIntent(intent: Intent) {
        super.onNewIntent(intent)
        setIntent(intent)
        handleDeepLink(intent)
    }

    private fun handleDeepLink(intent: Intent?) {
        val uri = intent?.data ?: return
        val uriStr = uri.toString()
        if (uriStr.startsWith("minadayo://") || uriStr.contains("access_token") || uriStr.contains("code=")) {
            webView.post {
                webView.evaluateJavascript("if (window.handleSupabaseAuthCallback) window.handleSupabaseAuthCallback('$uriStr');", null)
            }
        }
    }

    @SuppressLint("SetJavaScriptEnabled")
    private fun setupWebView() {
        val settings = webView.settings
        settings.javaScriptEnabled = true
        settings.domStorageEnabled = true
        settings.databaseEnabled = true
        settings.allowFileAccess = true
        settings.allowContentAccess = true
        settings.mediaPlaybackRequiresUserGesture = false
        settings.cacheMode = WebSettings.LOAD_DEFAULT
        settings.mixedContentMode = WebSettings.MIXED_CONTENT_ALWAYS_ALLOW
        settings.useWideViewPort = false
        settings.loadWithOverviewMode = false
        settings.setSupportZoom(false)

        // Custom User Agent to ensure full compatibility with modern Google Auth & WebRTC
        val defaultUa = settings.userAgentString
        settings.userAgentString = defaultUa.replace("; wv", "")

        // Hardware acceleration
        webView.setLayerType(View.LAYER_TYPE_HARDWARE, null)

        val assetLoader = WebViewAssetLoader.Builder()
            .addPathHandler("/assets/", WebViewAssetLoader.AssetsPathHandler(this))
            .build()

        webView.addJavascriptInterface(AndroidBridge(this), "AndroidBridge")

        webView.webViewClient = object : WebViewClient() {
            override fun shouldInterceptRequest(
                view: WebView?,
                request: WebResourceRequest?
            ): WebResourceResponse? {
                val url = request?.url ?: return null
                if (url.path?.endsWith("/runtime-config.js") == true) {
                    return runtimeConfigResponse()
                }
                return assetLoader.shouldInterceptRequest(url)
            }

            override fun shouldOverrideUrlLoading(
                view: WebView?,
                request: WebResourceRequest?
            ): Boolean {
                val url = request?.url?.toString() ?: return false

                if (url.startsWith("telebirr://") || url.startsWith("intent://") || url.startsWith("tel:") || url.startsWith("tg://") || url.startsWith("whatsapp://") || url.startsWith("mailto:")) {
                    return try {
                        val intent = Intent(Intent.ACTION_VIEW, Uri.parse(url)).apply {
                            addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)
                        }
                        startActivity(intent)
                        true
                    } catch (e: Exception) {
                        if (url.startsWith("telebirr://")) {
                            val launchIntent = packageManager.getLaunchIntentForPackage("cn.tydic.ethiopay")
                            if (launchIntent != null) {
                                startActivity(launchIntent)
                                return true
                            }
                        }
                        Toast.makeText(this@MainActivity, "Could not open link: ${e.message}", Toast.LENGTH_SHORT).show()
                        false
                    }
                }
                return false
            }

            override fun onPageStarted(view: WebView?, url: String?, favicon: Bitmap?) {
                super.onPageStarted(view, url, favicon)
                injectTelegramMock(view)
            }

            override fun onPageFinished(view: WebView?, url: String?) {
                super.onPageFinished(view, url)
                injectTelegramMock(view)
            }
        }

        webView.webChromeClient = object : WebChromeClient() {
            override fun onShowFileChooser(
                webView: WebView?,
                filePathCallback: ValueCallback<Array<Uri>>?,
                fileChooserParams: FileChooserParams?
            ): Boolean {
                fileUploadCallback?.onReceiveValue(null)
                fileUploadCallback = filePathCallback

                val takePictureIntent = Intent(MediaStore.ACTION_IMAGE_CAPTURE)
                val contentSelectionIntent = Intent(Intent.ACTION_GET_CONTENT).apply {
                    addCategory(Intent.CATEGORY_OPENABLE)
                    type = "image/*"
                }

                val chooserIntent = Intent(Intent.ACTION_CHOOSER).apply {
                    putExtra(Intent.EXTRA_INTENT, contentSelectionIntent)
                    putExtra(Intent.EXTRA_TITLE, "Capture or Select Fayda ID Image")
                    putExtra(Intent.EXTRA_INITIAL_INTENTS, arrayOf(takePictureIntent))
                }

                try {
                    fileChooserLauncher.launch(chooserIntent)
                } catch (e: Exception) {
                    try {
                        val fallbackIntent = fileChooserParams?.createIntent() ?: contentSelectionIntent
                        fileChooserLauncher.launch(fallbackIntent)
                    } catch (e2: Exception) {
                        fileUploadCallback?.onReceiveValue(null)
                        fileUploadCallback = null
                        return false
                    }
                }
                return true
            }

            override fun onPermissionRequest(request: PermissionRequest?) {
                runOnUiThread {
                    request?.grant(request.resources)
                }
            }

            override fun onGeolocationPermissionsShowPrompt(
                origin: String?,
                callback: GeolocationPermissions.Callback?
            ) {
                callback?.invoke(origin, true, false)
            }
        }

        webView.loadUrl("https://appassets.androidplatform.net/assets/index.html")
    }

    private fun runtimeConfigResponse(): WebResourceResponse {
        val js = "window.__APP_CONFIG__={apiBase:\"${BuildConfig.API_BASE_URL}\",debugBuild:${BuildConfig.DEBUG}};"
        val bytes = js.toByteArray(Charsets.UTF_8)
        return WebResourceResponse("application/javascript", "utf-8", ByteArrayInputStream(bytes))
    }

    private fun injectTelegramMock(view: WebView?) {
        val js = """
            (function() {
                if (!window.Telegram) window.Telegram = {};
                if (!window.Telegram.WebApp) {
                    window.Telegram.WebApp = {
                        initData: "",
                        initDataUnsafe: {
                            user: {
                                id: 100000001,
                                first_name: "Minadayo",
                                last_name: "Passenger",
                                username: "passenger",
                                language_code: "en"
                            }
                        },
                        version: "7.0",
                        platform: "android",
                        colorScheme: "dark",
                        themeParams: {
                            bg_color: "#0B1120",
                            text_color: "#F8FAFC",
                            hint_color: "#94A3B8",
                            link_color: "#10B981",
                            button_color: "#10B981",
                            button_text_color: "#FFFFFF",
                            secondary_bg_color: "#1E293B"
                        },
                        isExpanded: true,
                        viewportHeight: window.innerHeight,
                        viewportStableHeight: window.innerHeight,
                        headerColor: "#0B1120",
                        backgroundColor: "#0B1120",
                        isClosingConfirmationEnabled: false,
                        BackButton: { isVisible: false, onClick: function(){}, offClick: function(){}, show: function(){}, hide: function(){} },
                        MainButton: { text: "CONTINUE", color: "#10B981", textColor: "#FFFFFF", isVisible: false, isActive: true, isProgressVisible: false, setText: function(t){ this.text = t; }, onClick: function(){}, offClick: function(){}, show: function(){ this.isVisible = true; }, hide: function(){ this.isVisible = false; }, enable: function(){ this.isActive = true; }, disable: function(){ this.isActive = false; }, showProgress: function(){ this.isProgressVisible = true; }, hideProgress: function(){ this.isProgressVisible = false; } },
                        HapticFeedback: {
                            impactOccurred: function(style) {
                                if (window.AndroidBridge && window.AndroidBridge.vibrate) {
                                    window.AndroidBridge.vibrate(30);
                                }
                            },
                            notificationOccurred: function(type) {
                                if (window.AndroidBridge && window.AndroidBridge.vibrate) {
                                    window.AndroidBridge.vibrate(50);
                                }
                            },
                            selectionChanged: function() {
                                if (window.AndroidBridge && window.AndroidBridge.vibrate) {
                                    window.AndroidBridge.vibrate(15);
                                }
                            }
                        },
                        ready: function() { console.log('[Telegram WebApp Shim] ready() called'); },
                        expand: function() { console.log('[Telegram WebApp Shim] expand() called'); },
                        close: function() { console.log('[Telegram WebApp Shim] close() called'); },
                        openLink: function(url) {
                            if (window.AndroidBridge && window.AndroidBridge.openUrl) {
                                window.AndroidBridge.openUrl(url);
                            } else {
                                window.open(url, '_blank');
                            }
                        },
                        openTelegramLink: function(url) { window.open(url, '_blank'); },
                        sendData: function(data) { console.log('[Telegram WebApp Shim] sendData:', data); },
                        showAlert: function(msg) {
                            if (window.AndroidBridge && window.AndroidBridge.toast) {
                                window.AndroidBridge.toast(msg);
                            } else {
                                alert(msg);
                            }
                        }
                    };
                }
            })();
        """.trimIndent()
        view?.evaluateJavascript(js, null)
    }

    private fun requestAppPermissions() {
        val permissions = mutableListOf(
            Manifest.permission.CAMERA,
            Manifest.permission.RECORD_AUDIO
        )
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.TIRAMISU) {
            permissions.add(Manifest.permission.POST_NOTIFICATIONS)
        }

        val needed = permissions.filter {
            ContextCompat.checkSelfPermission(this, it) != PackageManager.PERMISSION_GRANTED
        }
        if (needed.isNotEmpty()) {
            permissionLauncher.launch(needed.toTypedArray())
        }
    }

    class AndroidBridge(private val context: Context) {

        @JavascriptInterface
        fun openTelebirrApp(paymentUrl: String?) {
            try {
                val launchIntent = context.packageManager.getLaunchIntentForPackage("cn.tydic.ethiopay")
                if (launchIntent != null) {
                    launchIntent.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)
                    context.startActivity(launchIntent)
                } else if (!paymentUrl.isNullOrBlank()) {
                    val browserIntent = Intent(Intent.ACTION_VIEW, Uri.parse(paymentUrl)).apply {
                        addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)
                    }
                    context.startActivity(browserIntent)
                } else {
                    val marketIntent = Intent(Intent.ACTION_VIEW, Uri.parse("market://details?id=cn.tydic.ethiopay")).apply {
                        addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)
                    }
                    context.startActivity(marketIntent)
                }
            } catch (e: Exception) {
                Toast.makeText(context, "Telebirr error: ${e.message}", Toast.LENGTH_SHORT).show()
            }
        }

        @JavascriptInterface
        fun dialUssd(code: String) {
            try {
                val ussdUri = Uri.parse("tel:" + Uri.encode(code.ifBlank { "*127#" }))
                val dialIntent = Intent(Intent.ACTION_DIAL, ussdUri).apply {
                    addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)
                }
                context.startActivity(dialIntent)
            } catch (e: Exception) {
                Toast.makeText(context, "USSD error: ${e.message}", Toast.LENGTH_SHORT).show()
            }
        }

        @JavascriptInterface
        fun vibrate(durationMs: Long) {
            try {
                if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.S) {
                    val vibratorManager = context.getSystemService(Context.VIBRATOR_MANAGER_SERVICE) as? VibratorManager
                    vibratorManager?.defaultVibrator?.vibrate(
                        VibrationEffect.createOneShot(durationMs, VibrationEffect.DEFAULT_AMPLITUDE)
                    )
                } else {
                    @Suppress("DEPRECATION")
                    val vibrator = context.getSystemService(Context.VIBRATOR_SERVICE) as? Vibrator
                    vibrator?.vibrate(durationMs)
                }
            } catch (e: Exception) {}
        }

        @JavascriptInterface
        fun toast(message: String) {
            Toast.makeText(context, message, Toast.LENGTH_SHORT).show()
        }

        @JavascriptInterface
        fun log(tag: String?, message: String?) {
            android.util.Log.i("MinadayoJS", "[${tag ?: "APP"}] ${message ?: ""}")
        }

        @JavascriptInterface
        fun shareText(title: String, text: String) {
            try {
                val sendIntent = Intent().apply {
                    action = Intent.ACTION_SEND
                    putExtra(Intent.EXTRA_TEXT, text)
                    type = "text/plain"
                    addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)
                }
                val shareIntent = Intent.createChooser(sendIntent, title)
                context.startActivity(shareIntent)
            } catch (e: Exception) {}
        }

        @JavascriptInterface
        fun openExternalBrowser(url: String) {
            try {
                val browserIntent = Intent(Intent.ACTION_VIEW, Uri.parse(url)).apply {
                    addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)
                }
                context.startActivity(browserIntent)
            } catch (e: Exception) {
                Toast.makeText(context, "Could not open browser: ${e.message}", Toast.LENGTH_SHORT).show()
            }
        }
    }
}
