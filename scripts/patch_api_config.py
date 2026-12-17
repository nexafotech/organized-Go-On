file_path = "mobile/lib/core/config/api_config.dart"
with open(file_path, "r", encoding="utf-8") as f:
    text = f.read()

target = """    list.addAll([
      catalystDevelopmentUrl,
      localLanUrl,
      localDevUrl,
      catalystProductionUrl,
      catalystDevelopmentUrl,
      'http://10.50.3.43:8000',
      emulatorUrl,
    ]);"""

replacement = """    list.addAll([
      localDevUrl,
      catalystDevelopmentUrl,
      localLanUrl,
      'http://10.50.0.155:8000',
      catalystProductionUrl,
      emulatorUrl,
    ]);"""

if target in text:
    text = text.replace(target, replacement, 1)

target2 = """    // On physical mobile devices, default to verified live Zoho Catalyst AppSail endpoint
    return catalystDevelopmentUrl;"""

replacement2 = """    // On physical mobile devices, default to local dev / reverse bridge, with instant failover to Catalyst
    return localDevUrl;"""

if target2 in text:
    text = text.replace(target2, replacement2, 1)

with open(file_path, "w", encoding="utf-8") as f:
    f.write(text)

print("Updated api_config.dart successfully")
