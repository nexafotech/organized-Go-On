import 'dart:io';
import 'package:http/http.dart' as http;
import 'package:http/io_client.dart';
import 'certificate_pinning.dart';

http.Client createPlatformHttpClient({
  CertificatePinningConfig? pinningConfig,
  SecurityContext? securityContext,
}) {
  final config = pinningConfig ?? CertificatePinningConfig.fromEnvironment();
  if (!config.isReleasePinningActive) {
    // Debug and development builds MUST remain unpinned so local tooling/proxies work.
    return http.Client();
  }

  final ioClient = HttpClient(context: securityContext);
  ioClient.connectionFactory =
      (Uri uri, String? proxyHost, int? proxyPort) async {
    final int port =
        uri.hasPort ? uri.port : (uri.scheme == 'https' ? 443 : 80);

    if (uri.scheme == 'https' && config.shouldPinHost(uri.host)) {
      if (config.hasPlaceholderPins || !config.hasRequiredBackupPin) {
        throw const CertificatePinningException(kSecureConnectionFailedMessage);
      }
      if (proxyHost != null) {
        // Never allow an uninspected proxy tunnel to bypass SPKI pin verification.
        throw const CertificatePinningException(kSecureConnectionFailedMessage);
      }
      final task = await SecureSocket.startConnect(
        uri.host,
        port,
        context: securityContext,
      );
      return ConnectionTask.fromSocket(
        task.socket.then((SecureSocket secureSocket) {
          final X509Certificate? cert = secureSocket.peerCertificate;
          if (cert == null || !config.matchesCertificateDer(cert.der)) {
            secureSocket.destroy();
            throw const CertificatePinningException(
                kSecureConnectionFailedMessage);
          }
          return secureSocket;
        }),
        task.cancel,
      );
    }

    if (proxyHost != null && proxyPort != null) {
      return Socket.startConnect(proxyHost, proxyPort);
    }
    if (uri.scheme == 'https') {
      return SecureSocket.startConnect(
        uri.host,
        port,
        context: securityContext,
      );
    }
    return Socket.startConnect(uri.host, port);
  };

  return IOClient(ioClient);
}
