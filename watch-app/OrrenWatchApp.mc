// Minimal Garmin Connect IQ (Monkey C) starter for Coach Orren
// Supports:
//  1) 1-Button Live Check-In (POST /api/watch/checkin) -> <=140-char cue on watch screen
//  2) 1-Button Reroute Request (GPS lat/lon -> POST /api/watch/checkin mode="reroute")
//  3) 1-Button Launch Gemini / Orren on paired phone (Communications.openWebPage)
//
// Reference repos checked: LarsThunberg/GarminJSONWebRequestWidget, garmin/connectiq-apps

using Toybox.Activity;
using Toybox.Communications;
using Toybox.Position;
using Toybox.System;

class OrrenWatchClient {
    var baseUrl;
    var authToken;
    var onCueCallback;

    function initialize(serverBaseUrl, bearerToken, callback) {
        baseUrl = serverBaseUrl; // e.g. "https://your-orren-app.onrender.com"
        authToken = bearerToken;
        onCueCallback = callback;
    }

    // Press SELECT during a workout or race for a concise <=140-char cue
    function sendLiveCheckin(mode, noteText) {
        var info = Activity.getActivityInfo();
        var pos = Position.getInfo();

        var hr = (info != null && info.currentHeartRate != null) ? info.currentHeartRate : null;
        var distMi = (info != null && info.elapsedDistance != null) ? (info.elapsedDistance / 1609.344) : null;
        var elapsedMin = (info != null && info.elapsedTime != null) ? (info.elapsedTime / 60000.0) : null;

        var lat = null;
        var lon = null;
        if (pos != null && pos.position != null) {
            var deg = pos.position.toDegrees();
            lat = deg[0];
            lon = deg[1];
        }

        var payload = {
            "mode" => mode, // "workout", "race", or "reroute"
            "hr" => hr,
            "distance_mi" => distMi,
            "elapsed_min" => elapsedMin,
            "lat" => lat,
            "lon" => lon,
            "note" => noteText,
            "use_ai" => true
        };

        var options = {
            :method => Communications.HTTP_REQUEST_METHOD_POST,
            :headers => {
                "Content-Type" => Communications.REQUEST_CONTENT_TYPE_JSON,
                "Authorization" => "Bearer " + authToken
            },
            :responseType => Communications.HTTP_RESPONSE_CONTENT_TYPE_JSON
        };

        Communications.makeWebRequest(
            baseUrl + "/api/watch/checkin",
            payload,
            options,
            method(:onCheckinResponse)
        );
    }

    // Launch Gemini (or Orren) directly on the paired phone via Garmin Connect Mobile
    function launchGeminiOnPhone(url) {
        var target = (url != null) ? url : "https://gemini.google.com/app";
        Communications.openWebPage(target, null, null);
    }

    function onCheckinResponse(responseCode, data) {
        if (responseCode == 200 && data != null && data.hasKey("cue")) {
            if (onCueCallback != null) {
                onCueCallback.invoke(data["cue"], data["phone_handoff_url"]);
            }
        } else {
            System.println("Orren check-in failed: HTTP " + responseCode);
            if (onCueCallback != null) {
                onCueCallback.invoke("Sync failed (" + responseCode + "). Check phone BT.", null);
            }
        }
    }
}
