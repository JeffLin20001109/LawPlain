package com.lawplain.app

import android.annotation.SuppressLint
import android.app.Activity
import android.content.ActivityNotFoundException
import android.content.Intent
import android.net.Uri
import android.os.Build
import android.os.Bundle
import android.util.Log
import android.view.Gravity
import android.view.View
import android.view.ViewGroup.LayoutParams.MATCH_PARENT
import android.view.ViewGroup.LayoutParams.WRAP_CONTENT
import android.view.WindowInsets
import android.webkit.WebResourceRequest
import android.webkit.WebResourceResponse
import android.webkit.WebView
import android.webkit.WebViewClient
import android.widget.Button
import android.widget.LinearLayout
import android.widget.TextView
import org.json.JSONObject
import java.io.ByteArrayInputStream
import java.io.File
import java.net.HttpURLConnection
import java.net.URL
import kotlin.concurrent.thread

class MainActivity : Activity() {
    private lateinit var web: WebView
    private lateinit var bar: Button
    private lateinit var store: ContentStore
    @Volatile private var loading = 0L
    @Volatile var ready = false
        private set
    private var lastCheck = 0L

    @SuppressLint("SetJavaScriptEnabled")
    override fun onCreate(saved: Bundle?) {
        super.onCreate(saved)
        val bundled = assets.open("version.json").use { JSONObject(it.readBytes().toString(Charsets.UTF_8)).getLong("version") }
        store = ContentStore(File(filesDir, "content"), bundled, { assets.open("index.html") }, BuildConfig.VERSION_CODE)

        web = WebView(this).apply {
            settings.javaScriptEnabled = true
            settings.allowFileAccess = false
            settings.allowContentAccess = false
            setBackgroundColor(getColor(R.color.bg))
            webViewClient = Client()
        }
        bar = Button(this).apply { visibility = View.GONE; gravity = Gravity.CENTER; isAllCaps = false }
        val root = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            addView(web, LinearLayout.LayoutParams(MATCH_PARENT, 0, 1f))
            addView(bar, LinearLayout.LayoutParams(MATCH_PARENT, WRAP_CONTENT))
            // Android 15 起畫面會延伸到狀態列與鍵盤下方，要自己留空間
            setOnApplyWindowInsetsListener { v, i ->
                if (Build.VERSION.SDK_INT >= 30) {
                    val s = i.getInsets(WindowInsets.Type.systemBars() or WindowInsets.Type.displayCutout() or WindowInsets.Type.ime())
                    v.setPadding(s.left, s.top, s.right, s.bottom)
                    WindowInsets.CONSUMED
                } else {
                    @Suppress("DEPRECATION")
                    v.setPadding(i.systemWindowInsetLeft, i.systemWindowInsetTop, i.systemWindowInsetRight, i.systemWindowInsetBottom)
                    @Suppress("DEPRECATION")
                    i.consumeSystemWindowInsets()
                }
            }
        }
        setContentView(root)
        show("")
    }

    override fun onStart() {
        super.onStart()
        val now = System.currentTimeMillis()
        if (now - lastCheck > CHECK_EVERY) { lastCheck = now; checkUpdate() }
    }

    /** 載入目前版本的內容；hash 是要停留的頁面 */
    private fun show(hash: String) {
        ready = false
        loading = store.beginLoad()
        // 網址帶版本號，換版時一定會重新讀取
        web.loadUrl("$ORIGIN/index.html?v=$loading$hash")
    }

    private inner class Client : WebViewClient() {
        override fun shouldInterceptRequest(v: WebView, r: WebResourceRequest): WebResourceResponse? {
            if (r.url.host != HOST) return null
            return try {
                if (r.url.path == "/index.html") WebResourceResponse("text/html", "utf-8", store.open(loading))
                else empty()
            } catch (e: Exception) { Log.e(TAG, "讀取內容失敗", e); empty() }
        }

        private fun empty() = WebResourceResponse("text/plain", "utf-8", 404, "Not Found", emptyMap(), ByteArrayInputStream(ByteArray(0)))

        override fun shouldOverrideUrlLoading(v: WebView, r: WebResourceRequest): Boolean {
            if (r.url.host == HOST) return false
            openLink(r.url)
            return true
        }

        override fun onPageFinished(v: WebView, url: String) {
            val version = loading
            if (!url.contains("v=$version")) return
            v.evaluateJavascript("(()=>{try{return LAWS.length>0&&!!document.querySelector('#home a,#list article,#list section')}catch(e){return false}})()") {
                if (version != loading || ready) return@evaluateJavascript
                if (it == "true") { ready = true; store.markGood(version) }
                else if (store.isDownloaded(version)) {
                    Log.w(TAG, "版本 $version 無法顯示，退回內建版"); store.markBad(version); show("")
                } else setContentView(TextView(this@MainActivity).apply {
                    setPadding(48, 160, 48, 48); textSize = 18f
                    text = "這支手機的網頁元件太舊，無法顯示。請到 Play 商店更新「Android System WebView」和 Chrome，再重新打開。"
                })
            }
        }
    }

    private fun checkUpdate() {
        if (BuildConfig.REPO.isEmpty()) return
        val base = "https://github.com/${BuildConfig.REPO}/releases"
        thread(isDaemon = true) {
            val result = try { store.update("$base/download/content/version.json", ::fetch) }
            catch (e: Exception) { Log.i(TAG, "這次沒有更新：$e"); return@thread } // 離線很正常，繼續用現有內容
            runOnUiThread {
                if (isDestroyed) return@runOnUiThread
                when (result) {
                    is UpdateResult.Ready -> offer("法條內容有新版，點這裡套用") {
                        bar.visibility = View.GONE
                        show(Uri.parse(web.url ?: "").encodedFragment?.let { "#$it" } ?: "")
                    }
                    UpdateResult.NeedsNewApp -> offer("有新版 App，點這裡下載") { openLink(Uri.parse("$base/tag/apk")) }
                    UpdateResult.UpToDate -> {}
                }
            }
        }
    }

    private fun offer(text: String, action: () -> Unit) {
        bar.text = text; bar.setOnClickListener { action() }; bar.visibility = View.VISIBLE
    }

    private fun fetch(url: String, limit: Int): ByteArray {
        val c = URL(url).openConnection() as HttpURLConnection
        c.connectTimeout = 15_000; c.readTimeout = 30_000; c.useCaches = false
        try {
            check(c.responseCode == 200) { "HTTP ${c.responseCode}" }
            return c.inputStream.use { it.readLimited(limit) }
        } finally { c.disconnect() }
    }

    private fun openLink(uri: Uri) {
        if (uri.scheme != "https" && uri.scheme != "http") return
        try { startActivity(Intent(Intent.ACTION_VIEW, uri)) } catch (_: ActivityNotFoundException) {}
    }

    @Deprecated("Deprecated in Java")
    override fun onBackPressed() {
        @Suppress("DEPRECATION")
        if (web.canGoBack()) web.goBack() else super.onBackPressed()
    }

    override fun onDestroy() { web.destroy(); super.onDestroy() }

    companion object {
        private const val TAG = "LawPlain"
        private const val HOST = "lawplain.invalid" // 不存在的網域：內容全部由 App 自己提供
        private const val ORIGIN = "https://$HOST"
        private const val CHECK_EVERY = 60 * 60 * 1000L
    }
}
