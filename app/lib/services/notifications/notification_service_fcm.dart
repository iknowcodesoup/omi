// Stub file for single-user mode - Firebase messaging removed
// This file exists only to prevent compile errors in files that haven't been updated yet

import 'dart:async';
import 'package:awesome_notifications/awesome_notifications.dart';
import 'package:omi/backend/schema/message.dart';
import 'package:omi/services/notifications/notification_interface.dart';

NotificationInterface createNotificationService() {
  return NoOpNotificationService();
}

class NoOpNotificationService implements NotificationInterface {
  final StreamController<ServerMessage> _messageController = StreamController<ServerMessage>.broadcast();

  @override
  Future<void> initialize() async {}

  @override
  Future<void> showNotification({
    required int id,
    required String title,
    required String body,
    Map<String, String?>? payload,
    bool wakeUpScreen = false,
    NotificationSchedule? schedule,
    NotificationLayout layout = NotificationLayout.Default,
  }) async {}

  @override
  Future<bool> requestNotificationPermissions() async => false;

  @override
  Future<void> register() async {}

  @override
  Future<String> getTimeZone() async => 'UTC';

  @override
  Future<void> saveFcmToken(String? token) async {}

  @override
  void saveNotificationToken() {}

  @override
  Future<bool> hasNotificationPermissions() async => false;

  @override
  Future<void> createNotification({
    String title = '',
    String body = '',
    int notificationId = 1,
    Map<String, String?>? payload,
  }) async {}

  @override
  void clearNotification(int id) {}

  @override
  Future<void> listenForMessages() async {}

  @override
  Stream<ServerMessage> get listenForServerMessages => _messageController.stream;
}
