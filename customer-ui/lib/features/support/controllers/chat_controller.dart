import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../core/services/support_service.dart';

class ChatState {
  const ChatState({
    this.messages = const <SupportChatHistoryMessage>[],
    this.isEscalated = false,
    this.awaitingEscalationDescription = false,
    this.busy = false,
    this.lastError,
  });

  final List<SupportChatHistoryMessage> messages;
  final bool isEscalated;
  final bool awaitingEscalationDescription;
  final bool busy;
  final String? lastError;

  ChatState copyWith({
    List<SupportChatHistoryMessage>? messages,
    bool? isEscalated,
    bool? awaitingEscalationDescription,
    bool? busy,
    String? lastError,
  }) {
    return ChatState(
      messages: messages ?? this.messages,
      isEscalated: isEscalated ?? this.isEscalated,
      awaitingEscalationDescription:
          awaitingEscalationDescription ?? this.awaitingEscalationDescription,
      busy: busy ?? this.busy,
      lastError: lastError,
    );
  }
}

enum _ChatIntent {
  trackRide,
  paymentIssue,
  forgotItem,
}

class ChatController extends StateNotifier<ChatState> {
  ChatController({required SupportService supportService})
      : _supportService = supportService,
        super(const ChatState());

  final SupportService _supportService;

  static final RegExp _safetyRegex = RegExp(
    r'(accident|emergency|police|harassment|SOS|threat)',
    caseSensitive: false,
  );

  static final RegExp _sentimentRegex = RegExp(
    r'(stupid|useless|scam|fraud|cheat|idiot)',
    caseSensitive: false,
  );

  static const String _fallbackMessage =
      'I can only help with Tracking, Payments, or Lost Items. For anything else, please describe your issue to escalate.';

  _ChatIntent? _detectIntent(String message) {
    final normalized = message.trim().toLowerCase();

    if (normalized.contains('track') ||
        (normalized.contains('where') && normalized.contains('ride'))) {
      return _ChatIntent.trackRide;
    }

    if (normalized.contains('payment') ||
        normalized.contains('card') ||
        normalized.contains('charge')) {
      return _ChatIntent.paymentIssue;
    }

    if (normalized.contains('forgot') ||
        normalized.contains('lost') ||
        normalized.contains('left') ||
        (normalized.contains('item') && normalized.contains('ride'))) {
      return _ChatIntent.forgotItem;
    }

    return null;
  }

  void _addBotMessage(String content) {
    final nextMessages = List<SupportChatHistoryMessage>.from(state.messages)
      ..add(
        SupportChatHistoryMessage(
          role: SupportChatRole.bot,
          content: content,
          ts: DateTime.now(),
        ),
      );

    state = state.copyWith(messages: nextMessages);
  }

  Future<void> _escalate({
    required String trigger,
    required String userMessage,
    required String botMessage,
  }) async {
    if (state.busy) return;

    final connectingMessages = List<SupportChatHistoryMessage>.from(state.messages)
      ..add(
        SupportChatHistoryMessage(
          role: SupportChatRole.bot,
          content: botMessage,
          ts: DateTime.now(),
        ),
      );

    state = state.copyWith(
      messages: connectingMessages,
      busy: true,
      lastError: null,
    );

    try {
      await _supportService.escalateChat(
        message: userMessage,
        trigger: trigger,
        history: connectingMessages,
      );

      state = state.copyWith(
        busy: false,
        isEscalated: true,
        awaitingEscalationDescription: false,
      );
    } catch (e) {
      final failedMessages = List<SupportChatHistoryMessage>.from(connectingMessages)
        ..add(
          SupportChatHistoryMessage(
            role: SupportChatRole.bot,
            content: 'I could not reach Support right now. Please try again.',
            ts: DateTime.now(),
          ),
        );

      state = state.copyWith(
        messages: failedMessages,
        busy: false,
        lastError: e.toString(),
      );
    }
  }

  Future<void> sendMessage(String rawMessage) async {
    final message = rawMessage.trim();
    if (message.isEmpty) return;

    if (state.busy) return;

    final nextMessages = List<SupportChatHistoryMessage>.from(state.messages)
      ..add(
        SupportChatHistoryMessage(
          role: SupportChatRole.user,
          content: message,
          ts: DateTime.now(),
        ),
      );

    state = state.copyWith(messages: nextMessages, lastError: null);

    if (state.isEscalated) {
      _addBotMessage('A human agent has been notified. Please wait.');
      return;
    }

    if (_safetyRegex.hasMatch(message)) {
      await _escalate(
        trigger: 'safety',
        userMessage: message,
        botMessage:
            '🚨 I have detected an emergency. Connecting you to the Priority Response Team immediately.',
      );
      return;
    }

    if (_sentimentRegex.hasMatch(message)) {
      await _escalate(
        trigger: 'sentiment',
        userMessage: message,
        botMessage: 'I see you are upset. Connecting you to a Senior Agent now.',
      );
      return;
    }

    final intent = _detectIntent(message);
    if (intent != null) {
      switch (intent) {
        case _ChatIntent.trackRide:
          _addBotMessage(
            'To track your ride, open the live map on your Home screen.',
          );
          break;
        case _ChatIntent.paymentIssue:
          _addBotMessage(
            'For payment issues, verify your card details and try again. If you still need help, describe the issue to escalate.',
          );
          break;
        case _ChatIntent.forgotItem:
          _addBotMessage(
            'For lost items, try contacting your driver from your ride details. If you cannot reach them, describe what you lost to escalate.',
          );
          break;
      }

      state = state.copyWith(awaitingEscalationDescription: false);
      return;
    }

    if (state.awaitingEscalationDescription) {
      await _escalate(
        trigger: 'default',
        userMessage: message,
        botMessage: 'Connecting you to a human agent now.',
      );
      return;
    }

    _addBotMessage(_fallbackMessage);
    state = state.copyWith(awaitingEscalationDescription: true);
  }
}

final chatControllerProvider =
    StateNotifierProvider<ChatController, ChatState>((ref) {
  final supportService = ref.read(supportServiceProvider);
  return ChatController(supportService: supportService);
});
