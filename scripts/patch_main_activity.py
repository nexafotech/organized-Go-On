with open('mobile/android/app/src/main/kotlin/com/aifaceattendance/mobile_app/MainActivity.kt', 'r', encoding='utf-8') as f:
    code = f.read()

if 'AUTOMATION_CHANNEL' not in code:
    insertion = """    companion object {
        private const val AUTOMATION_CHANNEL = "com.aifaceattendance.mobile_app/automation"
        private var automationChannel: MethodChannel? = null
        private var pendingAction: Map<String, Any?>? = null

        fun dispatchAutomation(map: Map<String, Any?>) {
            val ch = automationChannel
            if (ch != null) {
                ch.invokeMethod("onAction", map)
            } else {
                pendingAction = map
            }
        }
    }

    override fun onNewIntent(intent: Intent) {
        super.onNewIntent(intent)
        handleIntent(intent)
    }

    private fun handleIntent(intent: Intent?) {
        if (intent == null) return
        val action = intent.getStringExtra("GOON_ACTION") ?: return
        val map = mutableMapOf<String, Any?>("action" to action)
        intent.getStringExtra("GOON_USER")?.let { map["user"] = it }
        intent.getStringExtra("GOON_PASS")?.let { map["pass"] = it }
        intent.getStringExtra("GOON_ROLE")?.let { map["role"] = it }
        intent.getStringExtra("GOON_THEME")?.let { map["theme"] = it }
        intent.getStringExtra("GOON_ROUTE")?.let { map["route"] = it }
        val tab = intent.getIntExtra("GOON_TAB", -1)
        if (tab >= 0) map["tab"] = tab
        dispatchAutomation(map)
    }
"""
    code = code.replace("class MainActivity : FlutterActivity() {", "class MainActivity : FlutterActivity() {\n" + insertion)
    
    engine_insert = """        val autoCh = MethodChannel(flutterEngine.dartExecutor.binaryMessenger, AUTOMATION_CHANNEL)
        automationChannel = autoCh
        autoCh.setMethodCallHandler { call, result ->
            when (call.method) {
                "getPendingAction" -> {
                    val act = pendingAction
                    pendingAction = null
                    result.success(act)
                }
                else -> result.notImplemented()
            }
        }
        handleIntent(intent)
"""
    code = code.replace("super.configureFlutterEngine(flutterEngine)", "super.configureFlutterEngine(flutterEngine)\n\n" + engine_insert)
    
    with open('mobile/android/app/src/main/kotlin/com/aifaceattendance/mobile_app/MainActivity.kt', 'w', encoding='utf-8') as f:
        f.write(code)
    print("MainActivity.kt patched successfully!")
else:
    print("AUTOMATION_CHANNEL already in MainActivity.kt")
