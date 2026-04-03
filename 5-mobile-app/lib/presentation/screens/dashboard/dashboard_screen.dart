import 'package:flutter/material.dart';
import 'package:flutter_bloc/flutter_bloc.dart';
import 'package:syncfusion_flutter_charts/charts.dart';
import 'package:intl/intl.dart';
import 'package:provider/provider.dart';

import '../../../core/utils/logger.dart';
import '../../../data/models/farm.dart';
import '../../../data/models/device.dart';
import '../../../data/models/sensor_data.dart';
import '../../../data/models/alert.dart';
import '../../bloc/farm/farm_bloc.dart';
import '../../bloc/device/device_bloc.dart';
import '../../bloc/sensor_data/sensor_data_bloc.dart';
import '../../bloc/alert/alert_bloc.dart';
import '../../widgets/common/custom_card.dart';
import '../../widgets/common/loading_widget.dart';
import '../../widgets/common/error_widget.dart';
import '../../widgets/charts/sensor_chart.dart';
import '../../widgets/charts/health_gauge.dart';
import '../../widgets/alerts/alert_card.dart';
import '../../widgets/weather/weather_widget.dart';

class DashboardScreen extends StatefulWidget {
  const DashboardScreen({super.key});

  @override
  State<DashboardScreen> createState() => _DashboardScreenState();
}

class _DashboardScreenState extends State<DashboardScreen>
    with TickerProviderStateMixin {
  late TabController _tabController;
  Farm? _selectedFarm;
  final Logger _logger = Logger();

  @override
  void initState() {
    super.initState();
    _tabController = TabController(length: 3, vsync: this);
    
    // Load initial data
    _loadData();
  }

  @override
  void dispose() {
    _tabController.dispose();
    super.dispose();
  }

  void _loadData() {
    // Load farms
    context.read<FarmBloc>().add(LoadFarms());
    
    // Load devices
    context.read<DeviceBloc>().add(LoadDevices());
    
    // Load alerts
    context.read<AlertBloc>().add(LoadAlerts());
  }

  void _onFarmChanged(Farm? farm) {
    setState(() {
      _selectedFarm = farm;
    });
    
    if (farm != null) {
      // Load devices for selected farm
      context.read<DeviceBloc>().add(LoadDevices(farmId: farm.id));
      
      // Load sensor data for selected farm
      context.read<SensorDataBloc>().add(LoadSensorData(farmId: farm.id));
    }
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      body: NestedScrollView(
        headerSliverBuilder: (context, innerBoxIsScrolled) {
          return [
            SliverAppBar(
              expandedHeight: 200,
              floating: false,
              pinned: true,
              backgroundColor: Theme.of(context).colorScheme.primary,
              flexibleSpace: FlexibleSpaceBar(
                title: Text(
                  'Smart Agriculture',
                  style: Theme.of(context).textTheme.headlineMedium?.copyWith(
                    color: Colors.white,
                    fontWeight: FontWeight.bold,
                  ),
                ),
                background: Container(
                  decoration: BoxDecoration(
                    gradient: LinearGradient(
                      begin: Alignment.topCenter,
                      end: Alignment.bottomCenter,
                      colors: [
                        Theme.of(context).colorScheme.primary,
                        Theme.of(context).colorScheme.primary.withOpacity(0.8),
                      ],
                    ),
                  ),
                  child: Stack(
                    children: [
                      Positioned(
                        bottom: 20,
                        right: 20,
                        child: _buildFarmSelector(),
                      ),
                    ],
                  ),
                ),
              ),
              bottom: TabBar(
                controller: _tabController,
                tabs: const [
                  Tab(icon: Icon(Icons.dashboard), text: 'Overview'),
                  Tab(icon: Icon(Icons.sensors), text: 'Sensors'),
                  Tab(icon: Icon(Icons.warning), text: 'Alerts'),
                ],
              ),
            ),
          ];
        },
        body: TabBarView(
          controller: _tabController,
          children: [
            _buildOverviewTab(),
            _buildSensorsTab(),
            _buildAlertsTab(),
          ],
        ),
      ),
      floatingActionButton: FloatingActionButton(
        onPressed: _refreshData,
        child: const Icon(Icons.refresh),
      ),
    );
  }

  Widget _buildFarmSelector() {
    return BlocBuilder<FarmBloc, FarmState>(
      builder: (context, state) {
        if (state is FarmLoaded) {
          return Container(
            padding: const EdgeInsets.symmetric(horizontal: 12),
            decoration: BoxDecoration(
              color: Colors.white.withOpacity(0.2),
              borderRadius: BorderRadius.circular(20),
              border: Border.all(color: Colors.white.withOpacity(0.3)),
            ),
            child: DropdownButtonHideUnderline(
              child: DropdownButton<Farm>(
                value: _selectedFarm ?? state.farms.first,
                items: state.farms.map((farm) {
                  return DropdownMenuItem<Farm>(
                    value: farm,
                    child: Text(
                      farm.name,
                      style: const TextStyle(color: Colors.white),
                    ),
                  );
                }).toList(),
                onChanged: _onFarmChanged,
                icon: const Icon(Icons.arrow_drop_down, color: Colors.white),
                dropdownColor: Theme.of(context).colorScheme.primary,
              ),
            ),
          );
        }
        return const SizedBox.shrink();
      },
    );
  }

  Widget _buildOverviewTab() {
    return RefreshIndicator(
      onRefresh: _refreshData,
      child: SingleChildScrollView(
        physics: const AlwaysScrollableScrollPhysics(),
        padding: const EdgeInsets.all(16),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            // Weather Widget
            const WeatherWidget(),
            const SizedBox(height: 16),
            
            // Quick Stats
            _buildQuickStats(),
            const SizedBox(height: 16),
            
            // Sensor Overview Chart
            _buildSensorOverview(),
            const SizedBox(height: 16),
            
            // Recent Alerts
            _buildRecentAlerts(),
            const SizedBox(height: 16),
            
            // Device Status
            _buildDeviceStatus(),
          ],
        ),
      ),
    );
  }

  Widget _buildQuickStats() {
    return CustomCard(
      child: Padding(
        padding: const EdgeInsets.all(16),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Text(
              'Quick Stats',
              style: Theme.of(context).textTheme.headlineMedium,
            ),
            const SizedBox(height: 16),
            Row(
              children: [
                Expanded(
                  child: _buildStatItem(
                    'Active Devices',
                    _getActiveDeviceCount(),
                    Icons.devices,
                    Colors.green,
                  ),
                ),
                Expanded(
                  child: _buildStatItem(
                    'Active Alerts',
                    _getActiveAlertCount(),
                    Icons.warning,
                    Colors.orange,
                  ),
                ),
              ],
            ),
            const SizedBox(height: 16),
            Row(
              children: [
                Expanded(
                  child: _buildStatItem(
                    'Avg Temperature',
                    '${_getAverageTemperature()}°C',
                    Icons.thermostat,
                    Colors.blue,
                  ),
                ),
                Expanded(
                  child: _buildStatItem(
                    'Soil Moisture',
                    '${_getAverageMoisture()}%',
                    Icons.water_drop,
                    Colors.cyan,
                  ),
                ),
              ],
            ),
          ],
        ),
      ),
    );
  }

  Widget _buildStatItem(String title, String value, IconData icon, Color color) {
    return Container(
      padding: const EdgeInsets.all(12),
      decoration: BoxDecoration(
        color: color.withOpacity(0.1),
        borderRadius: BorderRadius.circular(12),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Row(
            children: [
              Icon(icon, color: color, size: 20),
              const SizedBox(width: 8),
              Expanded(
                child: Text(
                  title,
                  style: Theme.of(context).textTheme.bodyMedium,
                ),
              ),
            ],
          ),
          const SizedBox(height: 8),
          Text(
            value,
            style: Theme.of(context).textTheme.headlineMedium?.copyWith(
              color: color,
              fontWeight: FontWeight.bold,
            ),
          ),
        ],
      ),
    );
  }

  Widget _buildSensorOverview() {
    return BlocBuilder<SensorDataBloc, SensorDataState>(
      builder: (context, state) {
        if (state is SensorDataLoading) {
          return const CustomCard(child: LoadingWidget());
        } else if (state is SensorDataLoaded) {
          return CustomCard(
            child: Padding(
              padding: const EdgeInsets.all(16),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Text(
                    'Sensor Overview',
                    style: Theme.of(context).textTheme.headlineMedium,
                  ),
                  const SizedBox(height: 16),
                  SizedBox(
                    height: 200,
                    child: SensorChart(data: state.sensorData),
                  ),
                ],
              ),
            ),
          );
        } else if (state is SensorDataError) {
          return CustomCard(
            child: CommonErrorWidget(
              message: state.message,
              onRetry: () => context.read<SensorDataBloc>().add(LoadSensorData()),
            ),
          );
        }
        return const SizedBox.shrink();
      },
    );
  }

  Widget _buildRecentAlerts() {
    return BlocBuilder<AlertBloc, AlertState>(
      builder: (context, state) {
        if (state is AlertLoading) {
          return const CustomCard(child: LoadingWidget());
        } else if (state is AlertLoaded) {
          final recentAlerts = state.alerts.take(3).toList();
          if (recentAlerts.isEmpty) {
            return CustomCard(
              child: Padding(
                padding: const EdgeInsets.all(16),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text(
                      'Recent Alerts',
                      style: Theme.of(context).textTheme.headlineMedium,
                    ),
                    const SizedBox(height: 16),
                    const Center(
                      child: Text(
                        'No recent alerts',
                        style: TextStyle(color: Colors.grey),
                      ),
                    ),
                  ],
                ),
              ),
            );
          }
          
          return CustomCard(
            child: Padding(
              padding: const EdgeInsets.all(16),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Text(
                    'Recent Alerts',
                    style: Theme.of(context).textTheme.headlineMedium,
                  ),
                  const SizedBox(height: 16),
                  ...recentAlerts.map((alert) => AlertCard(alert: alert)),
                ],
              ),
            ),
          );
        } else if (state is AlertError) {
          return CustomCard(
            child: CommonErrorWidget(
              message: state.message,
              onRetry: () => context.read<AlertBloc>().add(LoadAlerts()),
            ),
          );
        }
        return const SizedBox.shrink();
      },
    );
  }

  Widget _buildDeviceStatus() {
    return BlocBuilder<DeviceBloc, DeviceState>(
      builder: (context, state) {
        if (state is DeviceLoading) {
          return const CustomCard(child: LoadingWidget());
        } else if (state is DeviceLoaded) {
          return CustomCard(
            child: Padding(
              padding: const EdgeInsets.all(16),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Text(
                    'Device Status',
                    style: Theme.of(context).textTheme.headlineMedium,
                  ),
                  const SizedBox(height: 16),
                  SizedBox(
                    height: 200,
                    child: _buildDeviceStatusChart(state.devices),
                  ),
                ],
              ),
            ),
          );
        } else if (state is DeviceError) {
          return CustomCard(
            child: CommonErrorWidget(
              message: state.message,
              onRetry: () => context.read<DeviceBloc>().add(LoadDevices()),
            ),
          );
        }
        return const SizedBox.shrink();
      },
    );
  }

  Widget _buildDeviceStatusChart(List<Device> devices) {
    final onlineDevices = devices.where((d) => d.isOnline).length;
    final offlineDevices = devices.length - onlineDevices;
    
    final data = [
      ChartData('Online', onlineDevices, Colors.green),
      ChartData('Offline', offlineDevices, Colors.red),
    ];
    
    return SfCircularChart(
      margin: const EdgeInsets.all(0),
      legend: Legend(
        isVisible: true,
        position: LegendPosition.bottom,
      ),
      series: <PieSeries<ChartData, String>>[
        PieSeries<ChartData, String>(
          dataSource: data,
          xValueMapper: (ChartData data, _) => data.category,
          yValueMapper: (ChartData data, _) => data.value,
          pointColorMapper: (ChartData data, _) => data.color,
          dataLabelSettings: const DataLabelSettings(
            isVisible: true,
            labelPosition: ChartDataLabelPosition.outside,
          ),
          enableTooltip: true,
        ),
      ],
    );
  }

  Widget _buildSensorsTab() {
    return RefreshIndicator(
      onRefresh: _refreshData,
      child: SingleChildScrollView(
        physics: const AlwaysScrollableScrollPhysics(),
        padding: const EdgeInsets.all(16),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Text(
              'Sensor Data',
              style: Theme.of(context).textTheme.headlineMedium,
            ),
            const SizedBox(height: 16),
            _buildSensorGrid(),
          ],
        ),
      ),
    );
  }

  Widget _buildSensorGrid() {
    return BlocBuilder<SensorDataBloc, SensorDataState>(
      builder: (context, state) {
        if (state is SensorDataLoading) {
          return const LoadingWidget();
        } else if (state is SensorDataLoaded) {
          final latestData = state.sensorData.isNotEmpty 
              ? state.sensorData.first 
              : null;
          
          if (latestData == null) {
            return const Center(
              child: Text('No sensor data available'),
            );
          }
          
          return GridView.count(
            shrinkWrap: true,
            physics: const NeverScrollableScrollPhysics(),
            crossAxisCount: 2,
            mainAxisSpacing: 16,
            crossAxisSpacing: 16,
            childAspectRatio: 1.5,
            children: [
              _buildSensorCard(
                'Temperature',
                '${latestData.temperature?.toStringAsFixed(1) ?? '--'}°C',
                Icons.thermostat,
                Colors.orange,
              ),
              _buildSensorCard(
                'Humidity',
                '${latestData.humidity?.toStringAsFixed(1) ?? '--'}%',
                Icons.water_drop,
                Colors.blue,
              ),
              _buildSensorCard(
                'Soil Moisture',
                '${latestData.soilMoisture?.toStringAsFixed(1) ?? '--'}%',
                Icons.opacity,
                Colors.cyan,
              ),
              _buildSensorCard(
                'Soil pH',
                latestData.soilPh?.toStringAsFixed(1) ?? '--',
                Icons.science,
                Colors.green,
              ),
              _buildSensorCard(
                'Light Intensity',
                '${(latestData.lightIntensity ?? 0).toInt()} lux',
                Icons.light_mode,
                Colors.yellow,
              ),
              _buildSensorCard(
                'Battery',
                '${latestData.batteryLevel ?? 0}%',
                Icons.battery_full,
                _getBatteryColor(latestData.batteryLevel ?? 0),
              ),
            ],
          );
        } else if (state is SensorDataError) {
          return CommonErrorWidget(
            message: state.message,
            onRetry: () => context.read<SensorDataBloc>().add(LoadSensorData()),
          );
        }
        return const SizedBox.shrink();
      },
    );
  }

  Widget _buildSensorCard(String title, String value, IconData icon, Color color) {
    return CustomCard(
      child: Padding(
        padding: const EdgeInsets.all(16),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Row(
              children: [
                Icon(icon, color: color, size: 24),
                const SizedBox(width: 8),
                Expanded(
                  child: Text(
                    title,
                    style: Theme.of(context).textTheme.bodyMedium,
                  ),
                ),
              ],
            ),
            const Spacer(),
            Text(
              value,
              style: Theme.of(context).textTheme.headlineMedium?.copyWith(
                color: color,
                fontWeight: FontWeight.bold,
              ),
            ),
          ],
        ),
      ),
    );
  }

  Widget _buildAlertsTab() {
    return RefreshIndicator(
      onRefresh: _refreshData,
      child: BlocBuilder<AlertBloc, AlertState>(
        builder: (context, state) {
          if (state is AlertLoading) {
            return const LoadingWidget();
          } else if (state is AlertLoaded) {
            if (state.alerts.isEmpty) {
              return const Center(
                child: Text('No alerts'),
              );
            }
            
            return ListView.builder(
              padding: const EdgeInsets.all(16),
              itemCount: state.alerts.length,
              itemBuilder: (context, index) {
                final alert = state.alerts[index];
                return AlertCard(alert: alert);
              },
            );
          } else if (state is AlertError) {
            return CommonErrorWidget(
              message: state.message,
              onRetry: () => context.read<AlertBloc>().add(LoadAlerts()),
            );
          }
          return const SizedBox.shrink();
        },
      ),
    );
  }

  Color _getBatteryColor(int level) {
    if (level > 60) return Colors.green;
    if (level > 30) return Colors.orange;
    return Colors.red;
  }

  int _getActiveDeviceCount() {
    // This would be calculated from the device state
    return 12; // Placeholder
  }

  int _getActiveAlertCount() {
    // This would be calculated from the alert state
    return 3; // Placeholder
  }

  double _getAverageTemperature() {
    // This would be calculated from sensor data
    return 24.5; // Placeholder
  }

  double _getAverageMoisture() {
    // This would be calculated from sensor data
    return 65.2; // Placeholder
  }

  Future<void> _refreshData() async {
    _loadData();
  }
}

class ChartData {
  ChartData(this.category, this.value, this.color);
  
  final String category;
  final int value;
  final Color color;
}
