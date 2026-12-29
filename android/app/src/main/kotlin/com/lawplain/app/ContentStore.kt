package com.lawplain.app

import org.json.JSONObject
import java.io.ByteArrayInputStream
import java.io.File
import java.io.InputStream
import java.security.MessageDigest
import java.util.zip.GZIPInputStream

/** 網路上的更新說明檔 version.json */
data class Manifest(val version: Long, val sha256: String, val size: Int, val url: String, val minShell: Int) {
    companion object {
        fun parse(text: String): Manifest = JSONObject(text).let {
            Manifest(it.getLong("version"), it.getString("sha256"), it.getInt("size"), it.getString("url"), it.optInt("minShell", 1))
        }
    }
}

sealed interface UpdateResult {
    data object UpToDate : UpdateResult
    data object NeedsNewApp : UpdateResult
    data class Ready(val version: Long) : UpdateResult
}

/**
 * 管理法條內容（單一 HTML 檔）。
 * APK 內建一份，下載的新版放在 dir；新版打不開時刪掉、退回內建版，而且不再下載同一版。
 */
class ContentStore(
    private val dir: File,
    private val bundledVersion: Long,
    private val bundled: () -> InputStream,
    private val shell: Int,
) {
    private val stateFile = File(dir, "state.json")
    private fun page(version: Long) = File(dir, "content-$version.html")

    private fun state(): JSONObject = try { JSONObject(stateFile.readText()) } catch (_: Exception) { JSONObject() }

    private fun save(change: JSONObject.() -> Unit) {
        dir.mkdirs()
        val tmp = File(dir, "state.tmp")
        tmp.writeText(state().apply(change).toString())
        if (!tmp.renameTo(stateFile)) throw java.io.IOException("無法寫入 ${stateFile.name}")
    }

    /** 目前該用哪一版 */
    @Synchronized
    fun version(): Long {
        val v = state().optLong("version", 0)
        return if (v > bundledVersion && page(v).isFile) v else bundledVersion
    }

    fun open(version: Long): InputStream = if (version == bundledVersion) bundled() else page(version).inputStream()

    fun isDownloaded(version: Long) = version != bundledVersion

    /** 即將顯示下載版。連續 MAX_TRIES 次都沒有成功顯示（例如一開就當掉）就退回內建版。 */
    @Synchronized
    fun beginLoad(): Long {
        val v = version()
        if (v == bundledVersion || state().optLong("good", 0) == v) return v
        val tries = state().optInt("tries", 0)
        if (tries >= MAX_TRIES) { markBad(v); return bundledVersion }
        save { put("tries", tries + 1) }
        return v
    }

    @Synchronized
    fun markGood(version: Long) {
        if (version == bundledVersion || state().optLong("good", 0) == version) return
        save { put("good", version); put("tries", 0) }
        dir.listFiles()?.filter { it.name.startsWith("content-") && it != page(version) }?.forEach { it.delete() }
    }

    @Synchronized
    fun markBad(version: Long) {
        if (version == bundledVersion) return
        save { put("bad", version); put("tries", 0); if (optLong("version", 0) == version) remove("version") }
        page(version).delete()
    }

    /** 檢查並下載新版。fetch 失敗會丟例外，現有內容不受影響。 */
    fun update(manifestUrl: String, fetch: (String, Int) -> ByteArray): UpdateResult {
        val m = Manifest.parse(String(fetch(manifestUrl, 64 * 1024), Charsets.UTF_8))
        if (m.version <= version() || m.version == state().optLong("bad", 0)) return UpdateResult.UpToDate
        if (m.minShell > shell) return UpdateResult.NeedsNewApp
        require(m.size in 1..MAX_SIZE) { "大小不合理：${m.size}" }
        require(m.url.startsWith("https://")) { "更新網址必須是 https" }
        val html = GZIPInputStream(ByteArrayInputStream(fetch(m.url, MAX_SIZE))).use { it.readLimited(m.size) }
        require(html.size == m.size && sha256(html) == m.sha256) { "下載的檔案不完整" }
        dir.mkdirs()
        val tmp = File(dir, "download.tmp")
        tmp.writeBytes(html)
        synchronized(this) {
            val target = page(m.version)
            if (!tmp.renameTo(target)) throw java.io.IOException("無法寫入 ${target.name}")
            save { put("version", m.version); put("tries", 0) }
        }
        return UpdateResult.Ready(m.version)
    }

    companion object {
        const val MAX_TRIES = 3
        const val MAX_SIZE = 64 * 1024 * 1024
        fun sha256(b: ByteArray): String =
            MessageDigest.getInstance("SHA-256").digest(b).joinToString("") { "%02x".format(it) }
    }
}

/** 最多讀 limit 個位元組，超過就丟例外 */
fun InputStream.readLimited(limit: Int): ByteArray {
    val out = java.io.ByteArrayOutputStream()
    val buf = ByteArray(64 * 1024)
    while (true) {
        val n = read(buf)
        if (n < 0) return out.toByteArray()
        require(out.size() + n <= limit) { "檔案超過上限" }
        out.write(buf, 0, n)
    }
}
