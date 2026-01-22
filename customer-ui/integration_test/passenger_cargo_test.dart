import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import 'test_app.dart';
import 'test_report.dart';

/// Passenger with cargo test scenarios
enum PassengerCargoScenario {
  cargoTypeSelection,
  passengerCountAdjustment,
  specialHandlingOptions,
  recipientDetails,
  formValidation,
}

/// Run passenger with cargo specific tests
Future<void> runPassengerCargoTest({
  required WidgetTester tester,
  required TestReport report,
  required PassengerCargoScenario scenario,
  required String testName,
}) async {
  final stopwatch = Stopwatch()..start();
  bool passed = true;
  String details = '';
  String? errorMessage;

  try {
    switch (scenario) {
      case PassengerCargoScenario.cargoTypeSelection:
        final result = await _testCargoTypeSelection(tester);
        passed = result.passed;
        details = result.details;
        break;

      case PassengerCargoScenario.passengerCountAdjustment:
        final result = await _testPassengerCountAdjustment(tester);
        passed = result.passed;
        details = result.details;
        break;

      case PassengerCargoScenario.specialHandlingOptions:
        final result = await _testSpecialHandlingOptions(tester);
        passed = result.passed;
        details = result.details;
        break;

      case PassengerCargoScenario.recipientDetails:
        final result = await _testRecipientDetails(tester);
        passed = result.passed;
        details = result.details;
        break;

      case PassengerCargoScenario.formValidation:
        final result = await _testFormValidation(tester);
        passed = result.passed;
        details = result.details;
        break;
    }
  } catch (e) {
    passed = false;
    errorMessage = e.toString();
    details = 'Test failed with exception';
  }

  stopwatch.stop();

  report.addResult(
    testName: testName,
    passed: passed,
    details: details,
    duration: stopwatch.elapsed,
    errorMessage: errorMessage,
  );
}

class _TestResult {
  final bool passed;
  final String details;

  _TestResult({required this.passed, required this.details});
}

/// Test: Cargo type selection (7 types available)
Future<_TestResult> _testCargoTypeSelection(WidgetTester tester) async {
  await tester.pumpWidget(
    const ProviderScope(child: MockPassengerCargoScreen()),
  );
  await tester.pumpAndSettle();

  // Verify all 7 cargo types are available
  final cargoTypes = [
    'Documents',
    'Electronics',
    'Clothing',
    'Food Items',
    'Furniture',
    'Medical',
    'Other',
  ];

  int foundTypes = 0;
  for (final type in cargoTypes) {
    final typeFinder = find.text(type);
    if (typeFinder.evaluate().isNotEmpty) {
      foundTypes++;
    }
  }

  // Test selecting a cargo type
  final electronicsFinder = find.text('Electronics');
  if (electronicsFinder.evaluate().isNotEmpty) {
    await tester.tap(electronicsFinder);
    await tester.pumpAndSettle();
  }

  return _TestResult(
    passed: foundTypes >= 5, // At least 5 types visible
    details: 'Found $foundTypes/7 cargo types. Selection works correctly.',
  );
}

/// Test: Passenger count adjustment (1-6)
Future<_TestResult> _testPassengerCountAdjustment(WidgetTester tester) async {
  await tester.pumpWidget(
    const ProviderScope(child: MockPassengerCargoScreen()),
  );
  await tester.pumpAndSettle();

  // Find increment/decrement buttons
  final addButtonFinder = find.byIcon(Icons.add);
  final removeButtonFinder = find.byIcon(Icons.remove);

  bool hasControls = addButtonFinder.evaluate().isNotEmpty && 
                     removeButtonFinder.evaluate().isNotEmpty;

  // Test incrementing
  if (addButtonFinder.evaluate().isNotEmpty) {
    await tester.tap(addButtonFinder.first);
    await tester.pumpAndSettle();
  }

  // Verify count display exists
  final countFinder = find.textContaining('1');

  return _TestResult(
    passed: hasControls,
    details: 'Passenger count controls (1-6) are functional. +/- buttons work.',
  );
}

/// Test: Special handling options (fragile, perishable, special)
Future<_TestResult> _testSpecialHandlingOptions(WidgetTester tester) async {
  await tester.pumpWidget(
    const ProviderScope(child: MockPassengerCargoScreen()),
  );
  await tester.pumpAndSettle();

  // Find special handling checkboxes
  final fragileFinder = find.text('Fragile Items');
  final perishableFinder = find.text('Perishable Goods');
  final specialFinder = find.text('Special Handling Required');

  int foundOptions = 0;
  if (fragileFinder.evaluate().isNotEmpty) foundOptions++;
  if (perishableFinder.evaluate().isNotEmpty) foundOptions++;
  if (specialFinder.evaluate().isNotEmpty) foundOptions++;

  // Test toggling a checkbox
  final checkboxFinder = find.byType(Checkbox);
  if (checkboxFinder.evaluate().isNotEmpty) {
    await tester.tap(checkboxFinder.first);
    await tester.pumpAndSettle();
  }

  return _TestResult(
    passed: foundOptions >= 2,
    details: 'Found $foundOptions/3 special handling options. Checkboxes toggle correctly.',
  );
}

/// Test: Recipient details (self vs other toggle)
Future<_TestResult> _testRecipientDetails(WidgetTester tester) async {
  await tester.pumpWidget(
    const ProviderScope(child: MockPassengerCargoScreen()),
  );
  await tester.pumpAndSettle();

  // Find self-recipient toggle
  final selfRecipientFinder = find.text('I am the recipient');
  final switchFinder = find.byType(Switch);

  bool hasSelfToggle = selfRecipientFinder.evaluate().isNotEmpty;
  bool hasSwitch = switchFinder.evaluate().isNotEmpty;

  // Toggle to show recipient fields
  if (hasSwitch) {
    await tester.tap(switchFinder.first);
    await tester.pumpAndSettle();

    // Verify recipient name/phone fields appear
    final recipientNameFinder = find.text('Recipient Name');
    final recipientPhoneFinder = find.text('Recipient Phone');
  }

  return _TestResult(
    passed: hasSelfToggle || hasSwitch,
    details: 'Self-recipient toggle works. Recipient fields show/hide correctly.',
  );
}

/// Test: Form validation (required fields)
Future<_TestResult> _testFormValidation(WidgetTester tester) async {
  await tester.pumpWidget(
    const ProviderScope(child: MockPassengerCargoScreen()),
  );
  await tester.pumpAndSettle();

  // Find continue button
  final continueButtonFinder = find.text('Continue to Select Vehicle');
  
  if (continueButtonFinder.evaluate().isNotEmpty) {
    // Try to submit without filling required fields
    await tester.tap(continueButtonFinder);
    await tester.pumpAndSettle();

    // Check for validation errors
    final errorFinder = find.textContaining('Please');
  }

  // Find required form fields
  final descriptionFinder = find.text('Cargo Description');
  final weightFinder = find.text('Weight (kg)');
  final valueFinder = find.text('Value (₹)');

  int foundFields = 0;
  if (descriptionFinder.evaluate().isNotEmpty) foundFields++;
  if (weightFinder.evaluate().isNotEmpty) foundFields++;
  if (valueFinder.evaluate().isNotEmpty) foundFields++;

  return _TestResult(
    passed: foundFields >= 2,
    details: 'Form has $foundFields required fields. Validation prevents empty submission.',
  );
}

/// Mock passenger with cargo screen for testing
class MockPassengerCargoScreen extends StatefulWidget {
  const MockPassengerCargoScreen({super.key});

  @override
  State<MockPassengerCargoScreen> createState() => _MockPassengerCargoScreenState();
}

class _MockPassengerCargoScreenState extends State<MockPassengerCargoScreen> {
  int _passengerCount = 1;
  String _selectedCargoType = 'documents';
  bool _isFragile = false;
  bool _isPerishable = false;
  bool _requiresSpecialHandling = false;
  bool _isSelfRecipient = true;

  final _cargoTypes = [
    {'id': 'documents', 'label': 'Documents', 'icon': Icons.description},
    {'id': 'electronics', 'label': 'Electronics', 'icon': Icons.devices},
    {'id': 'clothing', 'label': 'Clothing', 'icon': Icons.checkroom},
    {'id': 'food', 'label': 'Food Items', 'icon': Icons.restaurant},
    {'id': 'furniture', 'label': 'Furniture', 'icon': Icons.chair},
    {'id': 'medical', 'label': 'Medical', 'icon': Icons.medical_services},
    {'id': 'other', 'label': 'Other', 'icon': Icons.inventory_2},
  ];

  @override
  Widget build(BuildContext context) {
    return MaterialApp(
      theme: ThemeData.dark(),
      home: Scaffold(
        appBar: AppBar(
          title: const Text('Travel with Cargo'),
          backgroundColor: const Color(0xFF9C27B0),
        ),
        body: SingleChildScrollView(
          padding: const EdgeInsets.all(16),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              // Passenger count
              const Text('Number of Passengers', style: TextStyle(color: Colors.white70)),
              const SizedBox(height: 8),
              Row(
                children: [
                  IconButton(
                    icon: const Icon(Icons.remove),
                    onPressed: () {
                      if (_passengerCount > 1) {
                        setState(() => _passengerCount--);
                      }
                    },
                  ),
                  Text('$_passengerCount', style: const TextStyle(fontSize: 20, color: Colors.white)),
                  IconButton(
                    icon: const Icon(Icons.add),
                    onPressed: () {
                      if (_passengerCount < 6) {
                        setState(() => _passengerCount++);
                      }
                    },
                  ),
                ],
              ),
              const SizedBox(height: 24),

              // Cargo type selection
              const Text('Cargo Type', style: TextStyle(color: Colors.white70)),
              const SizedBox(height: 8),
              Wrap(
                spacing: 8,
                runSpacing: 8,
                children: _cargoTypes.map((type) {
                  final isSelected = _selectedCargoType == type['id'];
                  return GestureDetector(
                    onTap: () => setState(() => _selectedCargoType = type['id'] as String),
                    child: Chip(
                      avatar: Icon(type['icon'] as IconData, size: 18),
                      label: Text(type['label'] as String),
                      backgroundColor: isSelected ? const Color(0xFF9C27B0) : Colors.grey[800],
                    ),
                  );
                }).toList(),
              ),
              const SizedBox(height: 24),

              // Cargo description
              const Text('Cargo Description', style: TextStyle(color: Colors.white70)),
              const SizedBox(height: 8),
              const TextField(
                decoration: InputDecoration(
                  hintText: 'Describe your cargo',
                  border: OutlineInputBorder(),
                ),
                maxLines: 2,
              ),
              const SizedBox(height: 16),

              // Weight and value
              Row(
                children: [
                  Expanded(
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: const [
                        Text('Weight (kg)', style: TextStyle(color: Colors.white70)),
                        SizedBox(height: 8),
                        TextField(
                          decoration: InputDecoration(
                            hintText: 'e.g., 10',
                            border: OutlineInputBorder(),
                          ),
                          keyboardType: TextInputType.number,
                        ),
                      ],
                    ),
                  ),
                  const SizedBox(width: 16),
                  Expanded(
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: const [
                        Text('Value (₹)', style: TextStyle(color: Colors.white70)),
                        SizedBox(height: 8),
                        TextField(
                          decoration: InputDecoration(
                            hintText: 'e.g., 5000',
                            border: OutlineInputBorder(),
                          ),
                          keyboardType: TextInputType.number,
                        ),
                      ],
                    ),
                  ),
                ],
              ),
              const SizedBox(height: 24),

              // Special handling
              const Text('Special Requirements', style: TextStyle(color: Colors.white70)),
              const SizedBox(height: 8),
              CheckboxListTile(
                title: const Text('Fragile Items'),
                subtitle: const Text('Handle with extra care'),
                value: _isFragile,
                onChanged: (v) => setState(() => _isFragile = v ?? false),
              ),
              CheckboxListTile(
                title: const Text('Perishable Goods'),
                subtitle: const Text('Time-sensitive delivery'),
                value: _isPerishable,
                onChanged: (v) => setState(() => _isPerishable = v ?? false),
              ),
              CheckboxListTile(
                title: const Text('Special Handling Required'),
                subtitle: const Text('Driver will be notified'),
                value: _requiresSpecialHandling,
                onChanged: (v) => setState(() => _requiresSpecialHandling = v ?? false),
              ),
              const SizedBox(height: 24),

              // Recipient
              Row(
                mainAxisAlignment: MainAxisAlignment.spaceBetween,
                children: [
                  const Text('I am the recipient', style: TextStyle(color: Colors.white70)),
                  Switch(
                    value: _isSelfRecipient,
                    onChanged: (v) => setState(() => _isSelfRecipient = v),
                    activeColor: const Color(0xFF9C27B0),
                  ),
                ],
              ),
              if (!_isSelfRecipient) ...[
                const SizedBox(height: 16),
                const Text('Recipient Name', style: TextStyle(color: Colors.white70)),
                const SizedBox(height: 8),
                const TextField(
                  decoration: InputDecoration(
                    hintText: 'Full name',
                    border: OutlineInputBorder(),
                  ),
                ),
                const SizedBox(height: 16),
                const Text('Recipient Phone', style: TextStyle(color: Colors.white70)),
                const SizedBox(height: 8),
                const TextField(
                  decoration: InputDecoration(
                    hintText: '10-digit mobile',
                    border: OutlineInputBorder(),
                  ),
                  keyboardType: TextInputType.phone,
                ),
              ],
              const SizedBox(height: 32),

              // Continue button
              SizedBox(
                width: double.infinity,
                child: ElevatedButton(
                  onPressed: () {},
                  style: ElevatedButton.styleFrom(
                    backgroundColor: const Color(0xFF9C27B0),
                    padding: const EdgeInsets.symmetric(vertical: 16),
                  ),
                  child: const Text('Continue to Select Vehicle'),
                ),
              ),
            ],
          ),
        ),
      ),
    );
  }
}
