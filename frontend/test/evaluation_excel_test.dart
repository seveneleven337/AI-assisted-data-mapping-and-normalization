import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;
import 'package:norm_align/evaluation_api.dart';

class UploadClient extends http.BaseClient {
  int calls = 0;
  String? filename;
  List<int>? uploaded;
  @override
  Future<http.StreamedResponse> send(http.BaseRequest request) async {
    calls++;
    final multipart = request as http.MultipartRequest;
    expect(multipart.url.path, '/backend-responses');
    filename = multipart.files.single.filename;
    uploaded = await multipart.files.single.finalize().toBytes();
    return http.StreamedResponse(
      Stream.value('{"response_id":"saved-result"}'.codeUnits),
      201,
    );
  }
}

void main() {
  test(
    'Excel bytes and filename reach upload unchanged above JSON limit',
    () async {
      final client = UploadClient();
      final api = EvaluationApi(
        evaluateUrl: Uri.parse('http://localhost:8001/evaluate'),
        clientFactory: () => client,
      );
      final bytes = List<int>.filled(11 * 1024 * 1024, 0);
      bytes[0] = 80;
      bytes[1] = 75;
      expect(
        await api.uploadBackendResponse('result.XLSX', bytes),
        'saved-result',
      );
      expect(client.filename, 'result.XLSX');
      expect(client.uploaded, bytes);
    },
  );
  test('JSON retains its limit and CSV is not accepted as analysis', () async {
    final client = UploadClient();
    final api = EvaluationApi(
      evaluateUrl: Uri.parse('http://localhost:8001/evaluate'),
      clientFactory: () => client,
    );
    await expectLater(
      api.uploadBackendResponse(
        'result.json',
        List<int>.filled(10 * 1024 * 1024 + 1, 0),
      ),
      throwsA(isA<EvaluationApiException>()),
    );
    await expectLater(
      api.uploadBackendResponse(
        'result.xlsx',
        List<int>.filled(25 * 1024 * 1024 + 1, 0),
      ),
      throwsA(isA<EvaluationApiException>()),
    );
    await expectLater(
      api.uploadBackendResponse('result.csv', [1]),
      throwsA(isA<EvaluationApiException>()),
    );
    expect(client.calls, 0);
    expect(
      await api.uploadBackendResponse('result.json', '{}'.codeUnits),
      'saved-result',
    );
  });
}
