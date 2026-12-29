package com.lawplain.app

import android.graphics.Bitmap
import android.webkit.WebView
import android.view.ViewGroup
import androidx.test.core.app.ActivityScenario
import androidx.test.ext.junit.runners.AndroidJUnit4
import androidx.test.platform.app.InstrumentationRegistry
import org.junit.Assert.*
import org.junit.Before
import org.junit.Test
import org.junit.runner.RunWith
import java.io.File
import java.util.concurrent.CountDownLatch
import java.util.concurrent.TimeUnit

/** 在真的 Android 上打開 App：內建內容、下載的新版、壞掉的新版 */
@RunWith(AndroidJUnit4::class)
class AppTest {
    private val inst = InstrumentationRegistry.getInstrumentation()
    private val ctx = inst.targetContext
    private val dir = File(ctx.filesDir, "content")

    @Before fun clean() { dir.deleteRecursively() }

    private fun find(v: android.view.View): WebView? = v as? WebView ?: (v as? ViewGroup)?.let { g -> (0 until g.childCount).firstNotNullOfOrNull { find(g.getChildAt(it)) } }

    private fun js(s: ActivityScenario<MainActivity>, code: String): String {
        val done = CountDownLatch(1); var r = ""
        s.onActivity { a -> find(a.window.decorView)!!.evaluateJavascript(code) { r = it; done.countDown() } }
        assertTrue(done.await(20, TimeUnit.SECONDS)); return r
    }

    private fun waitReady(s: ActivityScenario<MainActivity>) {
        repeat(120) { var ok = false; s.onActivity { ok = it.ready }; if (ok) return; Thread.sleep(500) }
        fail("頁面沒有載入成功")
    }

    private fun shot(name: String) {
        Thread.sleep(1500)
        File(ctx.filesDir, "$name.png").outputStream().use { inst.uiAutomation.takeScreenshot().compress(Bitmap.CompressFormat.PNG, 90, it) }
    }

    private fun install(html: String) {
        dir.mkdirs(); File(dir, "content-9999999999.html").writeText(html); File(dir, "state.json").writeText("""{"version":9999999999}""")
    }

    @Test fun bundledContentWorks() = ActivityScenario.launch(MainActivity::class.java).use { s ->
        waitReady(s); shot("home")
        assertTrue(js(s, "LAWS.length").toInt() >= 18)
        js(s, "location.hash='#/B0000001'"); Thread.sleep(3000)
        assertEquals("\"民法\"", js(s, "document.getElementById('h1').textContent"))
        js(s, "document.getElementById('q').value='78年台上字第2062號';find()"); Thread.sleep(500)
        assertEquals("\"找到 1 則\"", js(s, "document.getElementById('count').textContent")); shot("search")
    }

    @Test fun downloadedContentIsUsed() {
        val html = ctx.assets.open("index.html").use { it.readBytes().toString(Charsets.UTF_8) }.replace("<title>白話法條", "<title>NEW白話法條")
        install(html.replace("<body>", "<body data-new=1>"))
        ActivityScenario.launch(MainActivity::class.java).use { s ->
            waitReady(s); assertEquals("\"1\"", js(s, "document.body.dataset.new||''"))
        }
    }

    @Test fun brokenContentFallsBack() {
        install("<html><body>broken</body></html>")
        ActivityScenario.launch(MainActivity::class.java).use { s ->
            waitReady(s); assertTrue(js(s, "LAWS.length").toInt() >= 18)
            assertFalse(File(dir, "content-9999999999.html").exists())
        }
    }
}
