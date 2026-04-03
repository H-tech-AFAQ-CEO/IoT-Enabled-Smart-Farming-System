import 'package:dio/dio.dart';
import 'package:retrofit/retrofit.dart';
import 'package:json_annotation/json_annotation.dart';

import '../models/auth_response.dart';
import '../models/farm.dart';
import '../models/device.dart';
import '../models/sensor_data.dart';
import '../models/alert.dart';
import '../models/user.dart';
import '../../core/config/app_config.dart';

part 'api_service.g.dart';

@RestApi()
abstract class ApiService {
  factory ApiService(Dio dio, {String baseUrl}) = _ApiService;

  // Authentication endpoints
  @POST('/api/v1/auth/login')
  Future<AuthResponse> login(@Body() Map<String, String> credentials);

  @POST('/api/v1/auth/register')
  Future<AuthResponse> register(@Body() Map<String, dynamic> userData);

  @POST('/api/v1/auth/refresh')
  Future<AuthResponse> refreshToken(@Body() Map<String, String> token);

  @POST('/api/v1/auth/logout')
  Future<void> logout();

  @GET('/api/v1/auth/me')
  Future<User> getCurrentUser();

  // Farm endpoints
  @GET('/api/v1/farms')
  Future<List<Farm>> getFarms();

  @POST('/api/v1/farms')
  Future<Farm> createFarm(@Body() Map<String, dynamic> farmData);

  @GET('/api/v1/farms/{farmId}')
  Future<Farm> getFarm(@Path('farmId') int farmId);

  @PUT('/api/v1/farms/{farmId}')
  Future<Farm> updateFarm(@Path('farmId') int farmId, @Body() Map<String, dynamic> farmData);

  @DELETE('/api/v1/farms/{farmId}')
  Future<void> deleteFarm(@Path('farmId') int farmId);

  // Device endpoints
  @GET('/api/v1/devices')
  Future<DeviceListResponse> getDevices(
    @Query('farm_id') int? farmId,
    @Query('field_id') int? fieldId,
    @Query('device_type') String? deviceType,
    @Query('is_online') bool? isOnline,
    @Query('page') int page,
    @Query('size') int size,
  );

  @POST('/api/v1/devices')
  Future<Device> createDevice(@Body() Map<String, dynamic> deviceData);

  @GET('/api/v1/devices/{deviceId}')
  Future<Device> getDevice(@Path('deviceId') String deviceId);

  @PUT('/api/v1/devices/{deviceId}')
  Future<Device> updateDevice(@Path('deviceId') String deviceId, @Body() Map<String, dynamic> deviceData);

  @DELETE('/api/v1/devices/{deviceId}')
  Future<void> deleteDevice(@Path('deviceId') String deviceId);

  @GET('/api/v1/devices/{deviceId}/data/latest')
  Future<SensorData> getLatestSensorData(@Path('deviceId') String deviceId);

  @GET('/api/v1/devices/{deviceId}/data')
  Future<SensorDataListResponse> getSensorData(
    @Path('deviceId') String deviceId,
    @Query('start_date') String? startDate,
    @Query('end_date') String? endDate,
    @Query('page') int page,
    @Query('size') int size,
  );

  @GET('/api/v1/devices/{deviceId}/statistics')
  Future<Map<String, dynamic>> getDeviceStatistics(
    @Path('deviceId') String deviceId,
    @Query('days') int days,
  );

  @POST('/api/v1/devices/{deviceId}/command')
  Future<Map<String, dynamic>> sendDeviceCommand(
    @Path('deviceId') String deviceId,
    @Body() Map<String, dynamic> command,
  );

  @GET('/api/v1/devices/{deviceId}/health')
  Future<Map<String, dynamic>> getDeviceHealth(@Path('deviceId') String deviceId);

  // Camera endpoints
  @GET('/api/v1/devices/{deviceId}/images')
  Future<List<CameraImage>> getCameraImages(
    @Path('deviceId') String deviceId,
    @Query('start_date') String? startDate,
    @Query('end_date') String? endDate,
    @Query('limit') int limit,
  );

  @GET('/api/v1/devices/{deviceId}/images/{imageId}/download')
  @DioResponseType(ResponseType.bytes)
  Future<Response<List<int>>> downloadCameraImage(
    @Path('deviceId') String deviceId,
    @Path('imageId') int imageId,
  );

  @POST('/api/v1/devices/{deviceId}/images/{imageId}/analyze')
  Future<Map<String, dynamic>> analyzeCameraImage(
    @Path('deviceId') String deviceId,
    @Path('imageId') int imageId,
  );

  // Alert endpoints
  @GET('/api/v1/alerts')
  Future<AlertListResponse> getAlerts(
    @Query('farm_id') int? farmId,
    @Query('severity') String? severity,
    @Query('is_active') bool? isActive,
    @Query('page') int page,
    @Query('size') int size,
  );

  @GET('/api/v1/alerts/{alertId}')
  Future<Alert> getAlert(@Path('alertId') int alertId);

  @PUT('/api/v1/alerts/{alertId}/acknowledge')
  Future<Alert> acknowledgeAlert(@Path('alertId') int alertId);

  @PUT('/api/v1/alerts/{alertId}/resolve')
  Future<Alert> resolveAlert(@Path('alertId') int alertId);

  // Weather endpoints
  @GET('/api/v1/weather/{farmId}')
  Future<Map<String, dynamic>> getWeatherData(@Path('farmId') int farmId);

  @GET('/api/v1/weather/{farmId}/forecast')
  Future<Map<String, dynamic>> getWeatherForecast(@Path('farmId') int farmId);

  // Analytics endpoints
  @GET('/api/v1/analytics/farm/{farmId}/overview')
  Future<Map<String, dynamic>> getFarmOverview(@Path('farmId') int farmId);

  @GET('/api/v1/analytics/farm/{farmId}/sensor-trends')
  Future<Map<String, dynamic>> getSensorTrends(
    @Path('farmId') int farmId,
    @Query('days') int days,
  );

  @GET('/api/v1/analytics/farm/{farmId}/yield-prediction')
  Future<Map<String, dynamic>> getYieldPrediction(@Path('farmId') int farmId);

  // Irrigation endpoints
  @GET('/api/v1/irrigation/schedules')
  Future<List<IrrigationSchedule>> getIrrigationSchedules(@Query('farm_id') int? farmId);

  @POST('/api/v1/irrigation/schedules')
  Future<IrrigationSchedule> createIrrigationSchedule(@Body() Map<String, dynamic> scheduleData);

  @PUT('/api/v1/irrigation/schedules/{scheduleId}')
  Future<IrrigationSchedule> updateIrrigationSchedule(
    @Path('scheduleId') int scheduleId,
    @Body() Map<String, dynamic> scheduleData,
  );

  @DELETE('/api/v1/irrigation/schedules/{scheduleId}')
  Future<void> deleteIrrigationSchedule(@Path('scheduleId') int scheduleId);

  // Fertilizer endpoints
  @GET('/api/v1/fertilizer/plans')
  Future<List<FertilizerPlan>> getFertilizerPlans(@Query('farm_id') int? farmId);

  @POST('/api/v1/fertilizer/plans')
  Future<FertilizerPlan> createFertilizerPlan(@Body() Map<String, dynamic> planData);

  @PUT('/api/v1/fertilizer/plans/{planId}')
  Future<FertilizerPlan> updateFertilizerPlan(
    @Path('planId') int planId,
    @Body() Map<String, dynamic> planData,
  );

  @DELETE('/api/v1/fertilizer/plans/{planId}')
  Future<void> deleteFertilizerPlan(@Path('planId') int planId);
}

class ApiClient {
  late ApiService _apiService;
  final Dio _dio;

  ApiClient() : _dio = Dio() {
    _setupDio();
    _apiService = ApiService(_dio, baseUrl: AppConfig.apiBaseUrl);
  }

  void _setupDio() {
    _dio.options = BaseOptions(
      baseUrl: AppConfig.apiBaseUrl,
      connectTimeout: const Duration(seconds: 30),
      receiveTimeout: const Duration(seconds: 30),
      headers: {
        'Content-Type': 'application/json',
        'Accept': 'application/json',
      },
    );

    // Add request interceptor for authentication
    _dio.interceptors.add(
      InterceptorsWrapper(
        onRequest: (options, handler) async {
          // Add auth token if available
          final token = await _getAuthToken();
          if (token != null) {
            options.headers['Authorization'] = 'Bearer $token';
          }
          handler.next(options);
        },
        onError: (error, handler) async {
          // Handle 401 Unauthorized - token refresh
          if (error.response?.statusCode == 401) {
            try {
              await _refreshToken();
              // Retry the original request
              final response = await _dio.fetch(error.requestOptions);
              handler.resolve(response);
            } catch (e) {
              handler.next(error);
            }
          } else {
            handler.next(error);
          }
        },
      ),
    );

    // Add logging interceptor in debug mode
    if (AppConfig.isDebugMode) {
      _dio.interceptors.add(
        LogInterceptor(
          requestBody: true,
          responseBody: true,
          logPrint: (object) {
            // Use your logger here
            print(object);
          },
        ),
      );
    }
  }

  Future<String?> _getAuthToken() async {
    // Implementation to get auth token from secure storage
    // This would use your secure storage service
    return null; // Placeholder
  }

  Future<void> _refreshToken() async {
    try {
      // Implementation to refresh token
      // This would call the refresh endpoint
    } catch (e) {
      // Handle refresh failure - logout user
      throw Exception('Token refresh failed');
    }
  }

  ApiService get api => _apiService;

  // Convenience methods for common operations
  Future<AuthResponse> login(String email, String password) async {
    return await _apiService.login({
      'email': email,
      'password': password,
    });
  }

  Future<AuthResponse> register(Map<String, dynamic> userData) async {
    return await _apiService.register(userData);
  }

  Future<void> logout() async {
    await _apiService.logout();
  }

  Future<List<Farm>> getFarms() async {
    return await _apiService.getFarms();
  }

  Future<DeviceListResponse> getDevices({
    int? farmId,
    int? fieldId,
    String? deviceType,
    bool? isOnline,
    int page = 1,
    int size = 20,
  }) async {
    return await _apiService.getDevices(
      farmId,
      fieldId,
      deviceType,
      isOnline,
      page,
      size,
    );
  }

  Future<SensorData> getLatestSensorData(String deviceId) async {
    return await _apiService.getLatestSensorData(deviceId);
  }

  Future<SensorDataListResponse> getSensorData(
    String deviceId, {
    DateTime? startDate,
    DateTime? endDate,
    int page = 1,
    int size = 100,
  }) async {
    return await _apiService.getSensorData(
      deviceId,
      startDate?.toIso8601String(),
      endDate?.toIso8601String(),
      page,
      size,
    );
  }

  Future<AlertListResponse> getAlerts({
    int? farmId,
    String? severity,
    bool? isActive,
    int page = 1,
    int size = 20,
  }) async {
    return await _apiService.getAlerts(
      farmId,
      severity,
      isActive,
      page,
      size,
    );
  }

  Future<Map<String, dynamic>> getWeatherData(int farmId) async {
    return await _apiService.getWeatherData(farmId);
  }

  Future<Map<String, dynamic>> getDeviceStatistics(String deviceId, {int days = 30}) async {
    return await _apiService.getDeviceStatistics(deviceId, days);
  }

  Future<Map<String, dynamic>> sendDeviceCommand(String deviceId, Map<String, dynamic> command) async {
    return await _apiService.sendDeviceCommand(deviceId, command);
  }

  Future<List<CameraImage>> getCameraImages(
    String deviceId, {
    DateTime? startDate,
    DateTime? endDate,
    int limit = 50,
  }) async {
    return await _apiService.getCameraImages(
      deviceId,
      startDate?.toIso8601String(),
      endDate?.toIso8601String(),
      limit,
    );
  }

  Future<Map<String, dynamic>> analyzeCameraImage(String deviceId, int imageId) async {
    return await _apiService.analyzeCameraImage(deviceId, imageId);
  }

  Future<Alert> acknowledgeAlert(int alertId) async {
    return await _apiService.acknowledgeAlert(alertId);
  }

  Future<Alert> resolveAlert(int alertId) async {
    return await _apiService.resolveAlert(alertId);
  }

  Future<List<IrrigationSchedule>> getIrrigationSchedules({int? farmId}) async {
    return await _apiService.getIrrigationSchedules(farmId);
  }

  Future<IrrigationSchedule> createIrrigationSchedule(Map<String, dynamic> scheduleData) async {
    return await _apiService.createIrrigationSchedule(scheduleData);
  }

  Future<List<FertilizerPlan>> getFertilizerPlans({int? farmId}) async {
    return await _apiService.getFertilizerPlans(farmId);
  }

  Future<FertilizerPlan> createFertilizerPlan(Map<String, dynamic> planData) async {
    return await _apiService.createFertilizerPlan(planData);
  }
}

// Response models
@JsonSerializable()
class DeviceListResponse {
  final List<Device> devices;
  final int total;
  final int page;
  final int size;
  final int pages;

  DeviceListResponse({
    required this.devices,
    required this.total,
    required this.page,
    required this.size,
    required this.pages,
  });

  factory DeviceListResponse.fromJson(Map<String, dynamic> json) =>
      _$DeviceListResponseFromJson(json);

  Map<String, dynamic> toJson() => _$DeviceListResponseToJson(this);
}

@JsonSerializable()
class SensorDataListResponse {
  final List<SensorData> data;
  final int total;
  final int page;
  final int size;
  final int pages;

  SensorDataListResponse({
    required this.data,
    required this.total,
    required this.page,
    required this.size,
    required this.pages,
  });

  factory SensorDataListResponse.fromJson(Map<String, dynamic> json) =>
      _$SensorDataListResponseFromJson(json);

  Map<String, dynamic> toJson() => _$SensorDataListResponseToJson(this);
}

@JsonSerializable()
class AlertListResponse {
  final List<Alert> alerts;
  final int total;
  final int page;
  final int size;
  final int pages;

  AlertListResponse({
    required this.alerts,
    required this.total,
    required this.page,
    required this.size,
    required this.pages,
  });

  factory AlertListResponse.fromJson(Map<String, dynamic> json) =>
      _$AlertListResponseFromJson(json);

  Map<String, dynamic> toJson() => _$AlertListResponseToJson(this);
}
