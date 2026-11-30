import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:shared_preferences/shared_preferences.dart';

import 'package:gereh_gosha/app.dart';

void main() {
  TestWidgetsFlutterBinding.ensureInitialized();

  setUp(() {
    SharedPreferences.setMockInitialValues({});
  });

  testWidgets('app starts on the Persian splash screen', (tester) async {
    await tester.pumpWidget(const ProviderScope(child: GerehGoshaApp()));
    await tester.pump();

    expect(find.text('گره‌گشا'), findsOneWidget);
    expect(find.textContaining('حسین بختیاری'), findsOneWidget);
    expect(find.byType(CircularProgressIndicator), findsOneWidget);

    // Dispose the splash timer without waiting for the full transition.
    await tester.pumpWidget(const SizedBox.shrink());
  });
}
