package com.lawplain.app

import org.junit.Assert.*
import org.junit.Before
import org.junit.Test
import java.io.ByteArrayOutputStream
import java.io.File
import java.io.IOException
import java.util.zip.GZIPOutputStream

class ContentStoreTest {
    private lateinit var dir: File
    private fun store(bundled: Long = 10, shell: Int = 1) = ContentStore(dir, bundled, { "內建".byteInputStream() }, shell)
    private fun ContentStore.text() = open(version()).use { it.readBytes().toString(Charsets.UTF_8) }

    private fun gz(s: String) = ByteArrayOutputStream().also { o -> GZIPOutputStream(o).use { it.write(s.toByteArray()) } }.toByteArray()
    private fun server(version: Long, body: String, sha: String? = null, minShell: Int = 1, url: String = "https://x/c.gz"): (String, Int) -> ByteArray {
        val b = body.toByteArray()
        val m = """{"version":$version,"sha256":"${sha ?: ContentStore.sha256(b)}","size":${b.size},"url":"$url","minShell":$minShell}"""
        return { u, _ -> if (u == "m") m.toByteArray() else gz(body) }
    }

    @Before fun setup() { dir = kotlin.io.path.createTempDirectory().toFile() }

    @Test fun downloadsAndSurvivesRestart() {
        assertEquals(UpdateResult.Ready(11), store().update("m", server(11, "新版")))
        assertEquals("新版", store().text())
        assertEquals(UpdateResult.UpToDate, store().update("m", server(11, "新版")))
    }

    @Test fun offlineKeepsContent() {
        store().update("m", server(11, "新版"))
        assertThrows(IOException::class.java) { store().update("m") { _, _ -> throw IOException("offline") } }
        assertEquals("新版", store().text())
    }

    @Test fun rejectsCorruptAndInsecure() {
        assertThrows(IllegalArgumentException::class.java) { store().update("m", server(11, "壞檔", sha = "00")) }
        assertThrows(IllegalArgumentException::class.java) { store().update("m", server(11, "新版", url = "http://x/c.gz")) }
        assertEquals("內建", store().text())
    }

    @Test fun ignoresOlder() = assertEquals(UpdateResult.UpToDate, store().update("m", server(9, "舊版")))

    @Test fun newerApkWinsOverOldDownload() {
        store().update("m", server(11, "新版"))
        assertEquals("內建", store(bundled = 12).text())
    }

    @Test fun badVersionRollsBackAndIsNotFetchedAgain() {
        val s = store(); s.update("m", server(11, "壞版")); s.markBad(11)
        assertEquals("內建", s.text())
        assertEquals(UpdateResult.UpToDate, store().update("m", server(11, "壞版")))
        assertEquals(UpdateResult.Ready(12), store().update("m", server(12, "修好")))
        assertEquals("修好", store().text())
    }

    @Test fun crashLoopRollsBackButGoodVersionStays() {
        store().update("m", server(11, "新版"))
        repeat(ContentStore.MAX_TRIES) { assertEquals(11L, store().beginLoad()) }
        assertEquals(10L, store().beginLoad())
        store().update("m", server(12, "新版二")); store().beginLoad(); store().markGood(12)
        repeat(10) { assertEquals(12L, store().beginLoad()) }
    }

    @Test fun asksForNewAppWhenShellTooOld() =
        assertEquals(UpdateResult.NeedsNewApp, store().update("m", server(11, "新版", minShell = 2)))
}
