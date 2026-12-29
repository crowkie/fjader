import java.util.Properties

plugins {
    id("com.android.application")
    id("org.jetbrains.kotlin.plugin.compose")
}
// The release key lives outside the project. Without it, builds are signed with the local debug key.
val signing = Properties().apply {
    val f = file(providers.gradleProperty("fjaderSigning").getOrElse("${System.getProperty("user.home")}/Android/fjader-signering/signering.properties"))
    if (f.isFile) f.inputStream().use(::load)
}

val geckoviewVersion = "162.0.20261218144139"
val engine = providers.gradleProperty("engine").getOrElse(geckoviewVersion)
val abi = providers.gradleProperty("abi").getOrElse("arm64-v8a")
val appVersion = providers.gradleProperty("fjaderVersion").getOrElse("0.2.0")

android {
    namespace = "se.fjader.android"
    compileSdk { version = release(37) { minorApiLevel = 2 } }
    defaultConfig {
        applicationId = "se.fjader.android"
        minSdk = 31
        targetSdk = 37
        versionName = appVersion
        versionCode = appVersion.split(".").fold(0) { n, p -> n * 100 + p.toInt() }
        ndk { abiFilters += abi }
    }
    signingConfigs {
        if (signing.isNotEmpty()) create("fjader") {
            storeFile = file(signing.getProperty("storeFile")); storePassword = signing.getProperty("storePassword")
            keyAlias = signing.getProperty("keyAlias"); keyPassword = signing.getProperty("keyPassword")
        }
    }
    buildTypes {
        release {
            isMinifyEnabled = true
            isShrinkResources = true
            proguardFiles(getDefaultProguardFile("proguard-android-optimize.txt"))
            signingConfig = signingConfigs.findByName("fjader") ?: signingConfigs.getByName("debug")
        }
    }
    buildFeatures { compose = true; buildConfig = true }
    androidResources { noCompress += "xpi" }
    // The engine is large. Packed libraries more than halve the download.
    packaging { jniLibs { useLegacyPackaging = true } }
}
dependencies {
    implementation(platform("androidx.compose:compose-bom:2026.12.00"))
    implementation("androidx.compose.ui:ui")
    implementation("androidx.compose.foundation:foundation")
    implementation("androidx.compose.material3:material3")
    implementation("androidx.activity:activity-compose:1.13.1")
    implementation("androidx.core:core-ktx:1.20.0")
    implementation("org.jetbrains.kotlinx:kotlinx-coroutines-android:1.11.0")
    implementation("com.caverock:androidsvg-aar:1.4")
    implementation("org.mozilla.geckoview:geckoview-$abi:$engine")
}
