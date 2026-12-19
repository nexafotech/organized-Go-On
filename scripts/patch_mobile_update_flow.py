from pathlib import Path

# 1. Patch mobile/lib/services/app_update_service.dart
p_svc = Path("mobile/lib/services/app_update_service.dart")
c_svc = p_svc.read_text(encoding="utf-8")

old_req = """    final request = http.Request('GET', Uri.parse(fullUrl));
    final response = await effectiveClient.send(request);

    if (response.statusCode != 200 && response.statusCode != 206) {
      throw HttpException(
        'Server returned HTTP ${response.statusCode} while downloading update',
      );
    }"""

new_req = """    final request = http.Request('GET', Uri.parse(fullUrl));
    request.followRedirects = true;
    request.maxRedirects = 5;
    final response = await effectiveClient.send(request);

    if (response.statusCode != 200 && response.statusCode != 206) {
      if (response.statusCode == 404) {
        throw const HttpException(
          'Update package is temporarily unavailable on the server (HTTP 404).',
        );
      }
      throw HttpException(
        'Server returned HTTP ${response.statusCode} while downloading update',
      );
    }"""

if old_req in c_svc:
    c_svc = c_svc.replace(old_req, new_req, 1)
    p_svc.write_text(c_svc, encoding="utf-8")
    print("APP_UPDATE_SERVICE_PATCHED_LF")
else:
    old_req_crlf = old_req.replace("\n", "\r\n")
    new_req_crlf = new_req.replace("\n", "\r\n")
    if old_req_crlf in c_svc:
        c_svc = c_svc.replace(old_req_crlf, new_req_crlf, 1)
        p_svc.write_text(c_svc, encoding="utf-8")
        print("APP_UPDATE_SERVICE_PATCHED_CRLF")
    else:
        print("ERROR: old_req not found in app_update_service.dart")

# 2. Patch mobile/lib/widgets/update/app_update_dialog.dart
p_dlg = Path("mobile/lib/widgets/update/app_update_dialog.dart")
c_dlg = p_dlg.read_text(encoding="utf-8")

clean_err_method = """  String _cleanErrorMessage(Object error) {
    var raw = error.toString();
    if (raw.startsWith('HttpException: ')) {
      raw = raw.substring('HttpException: '.length);
    } else if (raw.startsWith('Exception: ')) {
      raw = raw.substring('Exception: '.length);
    } else if (raw.startsWith('SocketException: ')) {
      return 'Network connection lost. Please check your internet connection and retry.';
    } else if (raw.startsWith('TimeoutException')) {
      return 'Connection timed out while downloading update. Please try again.';
    }
    if (raw.contains('404')) {
      return 'The update package is temporarily unavailable on the server (HTTP 404). You can continue using your installed version or try again later.';
    }
    return raw.trim();
  }

  Future<void> _startDownload() async {"""

old_start = """  Future<void> _startDownload() async {"""

old_catch = """    } catch (e) {
      if (mounted) {
        setState(() {
          _stage = UpdateDialogStage.error;
          _errorMessage = e.toString().replaceFirst('Exception: ', '');
        });
      }
    }"""

new_catch = """    } catch (e) {
      if (mounted) {
        setState(() {
          _stage = UpdateDialogStage.error;
          _errorMessage = _cleanErrorMessage(e);
        });
      }
    }"""

old_error_row = """        Row(
          children: [
            Expanded(
              child: OutlinedButton(
                onPressed: () {
                  if (info.isMandatory) {
                    setState(() {
                      _stage = UpdateDialogStage.available;
                    });
                  } else {
                    Navigator.of(context).pop();
                  }
                },
                style: OutlinedButton.styleFrom(
                  padding: const EdgeInsets.symmetric(vertical: 12),
                  side: BorderSide(color: colors.border),
                  shape: RoundedRectangleBorder(
                    borderRadius: BorderRadius.circular(12),
                  ),
                ),
                child: Text(
                  'Dismiss',
                  style: TextStyle("""

new_error_row = """        Row(
          children: [
            Expanded(
              child: OutlinedButton(
                onPressed: () {
                  if (info.isMandatory) {
                    if (_errorMessage.contains('404') || _errorMessage.contains('unavailable')) {
                      AppUpdateService.dismissForSession();
                      Navigator.of(context).pop();
                    } else {
                      setState(() {
                        _stage = UpdateDialogStage.available;
                      });
                    }
                  } else {
                    AppUpdateService.dismissForSession();
                    Navigator.of(context).pop();
                  }
                },
                style: OutlinedButton.styleFrom(
                  padding: const EdgeInsets.symmetric(vertical: 12),
                  side: BorderSide(color: colors.border),
                  shape: RoundedRectangleBorder(
                    borderRadius: BorderRadius.circular(12),
                  ),
                ),
                child: Text(
                  (info.isMandatory && (_errorMessage.contains('404') || _errorMessage.contains('unavailable')))
                      ? 'Continue to App'
                      : 'Dismiss',
                  style: TextStyle("""

if old_start in c_dlg:
    c_dlg = c_dlg.replace(old_start, clean_err_method, 1)

if old_catch in c_dlg:
    c_dlg = c_dlg.replace(old_catch, new_catch, 1)
else:
    c_dlg = c_dlg.replace(old_catch.replace("\n", "\r\n"), new_catch.replace("\n", "\r\n"), 1)

if old_error_row in c_dlg:
    c_dlg = c_dlg.replace(old_error_row, new_error_row, 1)
    p_dlg.write_text(c_dlg, encoding="utf-8")
    print("APP_UPDATE_DIALOG_PATCHED_LF")
else:
    old_row_crlf = old_error_row.replace("\n", "\r\n")
    new_row_crlf = new_error_row.replace("\n", "\r\n")
    if old_row_crlf in c_dlg:
        c_dlg = c_dlg.replace(old_row_crlf, new_row_crlf, 1)
        p_dlg.write_text(c_dlg, encoding="utf-8")
        print("APP_UPDATE_DIALOG_PATCHED_CRLF")
    else:
        print("ERROR: old_error_row not found in app_update_dialog.dart")

# 3. Patch mobile/lib/auth/screens/splash_screen.dart
p_spl = Path("mobile/lib/auth/screens/splash_screen.dart")
c_spl = p_spl.read_text(encoding="utf-8")

old_splash = """      final updateInfo = await AppUpdateService.checkForUpdate();
      if (updateInfo != null && updateInfo.updateAvailable && updateInfo.isMandatory && mounted) {
        await AppUpdateDialog.show(context, updateInfo);
        // If the mandatory dialog was dismissed or user returns without updating, do not navigate into app
        return;
      }"""

new_splash = """      final updateInfo = await AppUpdateService.checkForUpdate();
      if (updateInfo != null && updateInfo.updateAvailable && updateInfo.isMandatory && mounted) {
        await AppUpdateDialog.show(context, updateInfo);
      }"""

if old_splash in c_spl:
    c_spl = c_spl.replace(old_splash, new_splash, 1)
    p_spl.write_text(c_spl, encoding="utf-8")
    print("SPLASH_SCREEN_PATCHED_LF")
else:
    old_spl_crlf = old_splash.replace("\n", "\r\n")
    new_spl_crlf = new_splash.replace("\n", "\r\n")
    if old_spl_crlf in c_spl:
        c_spl = c_spl.replace(old_spl_crlf, new_spl_crlf, 1)
        p_spl.write_text(c_spl, encoding="utf-8")
        print("SPLASH_SCREEN_PATCHED_CRLF")
    else:
        print("ERROR: old_splash not found in splash_screen.dart")
