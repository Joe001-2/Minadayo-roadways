package com.minadayo.roadways.utils

import android.content.Context
import android.content.Intent
import android.net.Uri
import android.widget.Toast

object TelebirrHelper {

    private const val TELEBIRR_PACKAGE = "cn.tydic.ethiopay"

    /**
     * Checks whether Telebirr app is installed on the device.
     */
    fun isTelebirrInstalled(context: Context): Boolean {
        return try {
            context.packageManager.getPackageInfo(TELEBIRR_PACKAGE, 0)
            true
        } catch (e: Exception) {
            false
        }
    }

    /**
     * Attempts to open Telebirr app with fallback to Play Store or Web payment.
     */
    fun openTelebirrApp(context: Context, paymentUrl: String = "") {
        try {
            val launchIntent = context.packageManager.getLaunchIntentForPackage(TELEBIRR_PACKAGE)
            if (launchIntent != null) {
                launchIntent.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)
                context.startActivity(launchIntent)
            } else if (paymentUrl.isNotBlank()) {
                val browserIntent = Intent(Intent.ACTION_VIEW, Uri.parse(paymentUrl)).apply {
                    addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)
                }
                context.startActivity(browserIntent)
            } else {
                // Open Play Store to download Telebirr
                val marketIntent = Intent(Intent.ACTION_VIEW, Uri.parse("market://details?id=$TELEBIRR_PACKAGE")).apply {
                    addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)
                }
                context.startActivity(marketIntent)
            }
        } catch (e: Exception) {
            Toast.makeText(context, "Could not launch TeleBirr: ${e.message}", Toast.LENGTH_SHORT).show()
        }
    }

    /**
     * Dial USSD payment code for Telebirr (*127#)
     */
    fun dialTelebirrUssd(context: Context) {
        try {
            val ussdUri = Uri.parse("tel:" + Uri.encode("*127#"))
            val dialIntent = Intent(Intent.ACTION_DIAL, ussdUri).apply {
                addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)
            }
            context.startActivity(dialIntent)
        } catch (e: Exception) {
            Toast.makeText(context, "Unable to dial USSD: ${e.message}", Toast.LENGTH_SHORT).show()
        }
    }
}
