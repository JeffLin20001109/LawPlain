plugins {
    id("com.android.application")
    id("org.jetbrains.kotlin.android")
}

android {
    namespace = "com.lawplain.app"
    compileSdk = 35
    defaultConfig {
        applicationId = "com.lawplain.app"
        minSdk = 26
        targetSdk = 35
        // 外殼版本：只有改到 android/ 且要重新發 APK 時才加 1。內容更新不用動。
        versionCode = 1
        versionName = "1.0"
        testInstrumentationRunner = "androidx.test.runner.AndroidJUnitRunner"
        val repo = System.getenv("GITHUB_REPOSITORY") ?: ""
        buildConfigField("String", "REPO", "\"$repo\"")
    }
    buildFeatures { buildConfig = true }

    // 固定簽章金鑰：每版都用同一把，手機才能覆蓋安裝。沒有設定時用除錯金鑰（只供測試）。
    val fixed = System.getenv("ANDROID_KEYSTORE_FILE")?.let { file(it) }?.takeIf { it.exists() }?.let { store ->
        signingConfigs.create("fixed") {
            storeFile = store
            storeType = "pkcs12"
            storePassword = System.getenv("ANDROID_KEYSTORE_PASSWORD")
            keyAlias = "lawplain"
            keyPassword = System.getenv("ANDROID_KEYSTORE_PASSWORD")
        }
    }
    buildTypes {
        release {
            isMinifyEnabled = false
            signingConfig = fixed ?: signingConfigs.getByName("debug")
        }
    }
    compileOptions {
        sourceCompatibility = JavaVersion.VERSION_17
        targetCompatibility = JavaVersion.VERSION_17
    }
    kotlinOptions { jvmTarget = "17" }
}

dependencies {
    testImplementation("junit:junit:4.13.2")
    testImplementation("org.json:json:20240303")
    androidTestImplementation("androidx.test.ext:junit:1.2.1")
    androidTestImplementation("androidx.test:runner:1.6.2")
    androidTestImplementation("androidx.test:core:1.6.1")
}
