package com.friend.ios

import android.content.Intent
import androidx.annotation.NonNull
import android.Manifest
import android.content.pm.PackageManager
import androidx.core.app.ActivityCompat
import androidx.core.content.ContextCompat
import io.flutter.embedding.android.FlutterActivity
import io.flutter.embedding.engine.FlutterEngine
import io.flutter.plugin.common.MethodCall
import io.flutter.plugin.common.MethodChannel

class MainActivity: FlutterActivity() {
    private val CHANNEL = "com.friend.ios/notifyOnKill"
    private val LC3_CHANNEL = "com.friend.ios/lc3decoder"
    private var lc3Decoder: Lc3Decoder? = null

    override fun configureFlutterEngine(@NonNull flutterEngine: FlutterEngine) {
        super.configureFlutterEngine(flutterEngine)

        MethodChannel(flutterEngine.dartExecutor.binaryMessenger, CHANNEL).setMethodCallHandler {
            call, result ->
            if(call.method == "setNotificationOnKillService"){
                 val title = call.argument<String>("title")
                val description = call.argument<String>("description")

                val serviceIntent = Intent(this, NotificationOnKillService::class.java)

                serviceIntent.putExtra("title", title)
                serviceIntent.putExtra("description", description)

                startService(serviceIntent)
                result.success(true)
            }else{
                result.notImplemented()
            }
        }

        MethodChannel(flutterEngine.dartExecutor.binaryMessenger, LC3_CHANNEL).setMethodCallHandler {
            call, result ->
            when(call.method) {
                "decode" -> {
                    try {
                        val lc3Data = call.argument<ByteArray>("data")
                        val sampleRate = call.argument<Int>("sampleRate") ?: 16000
                        val channels = call.argument<Int>("channels") ?: 1

                        if (lc3Data == null) {
                            result.error("INVALID_ARGUMENT", "LC3 data is null", null)
                            return@setMethodCallHandler
                        }

                        if (lc3Decoder == null) {
                            lc3Decoder = Lc3Decoder(sampleRate, channels)
                        }

                        val pcmData = lc3Decoder?.decode(lc3Data)
                        result.success(pcmData)
                    } catch (e: Exception) {
                        result.error("DECODE_ERROR", e.message, null)
                    }
                }
                "release" -> {
                    lc3Decoder?.release()
                    lc3Decoder = null
                    result.success(null)
                }
                else -> result.notImplemented()
            }
        }
    }

    override fun onDestroy() {
        super.onDestroy()
        lc3Decoder?.release()
        lc3Decoder = null
    }

   

}