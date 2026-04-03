# Hardware Bill of Materials (BOM)

## 📋 Complete Node BOM

### Core Components
| Part | Description | Qty | Unit Cost | Total Cost | Supplier |
|------|-------------|-----|-----------|------------|----------|
| ESP32-WROOM-32 | WiFi + Bluetooth MCU | 1 | $6.50 | $6.50 | Espressif |
| SX1276 | LoRa Transceiver Module | 1 | $8.20 | $8.20 | Semtech |
| PCB Custom | 4-Layer FR4 PCB | 1 | $12.00 | $12.00 | JLCPCB |
| Enclosure | IP67 Weatherproof | 1 | $15.00 | $15.00 | Custom |

### Power System
| Part | Description | Qty | Unit Cost | Total Cost | Supplier |
|------|-------------|-----|-----------|------------|----------|
| Solar Panel | 6W Monocrystalline | 1 | $18.00 | $18.00 | Renogy |
| Li-ion Battery | 5000mAh 3.7V | 1 | $12.50 | $12.50 | Panasonic |
| BMS Board | 3A Protection Circuit | 1 | $4.80 | $4.80 | AliExpress |
| Voltage Regulator | 3.3V LDO | 2 | $0.80 | $1.60 | TI |
| DC-DC Boost | 5V 2A | 1 | $2.40 | $2.40 | Recom |

### Sensors
| Part | Description | Qty | Unit Cost | Total Cost | Supplier |
|------|-------------|-----|-----------|------------|----------|
| DHT22 | Temperature/Humidity | 1 | $4.50 | $4.50 | Adafruit |
| Soil Moisture | Capacitive Sensor | 1 | $6.80 | $6.80 | DF Robot |
| NPK Sensor | Soil Nutrient Analyzer | 1 | $28.00 | $28.00 | Atlas Scientific |
| pH Sensor | Soil pH Probe | 1 | $45.00 | $45.00 | Atlas Scientific |
| Light Sensor | BH1750 Lux Meter | 1 | $3.20 | $3.20 | ROHM |
| Camera Module | OV2640 2MP | 1 | $8.50 | $8.50 | Arducam |

### Communication
| Part | Description | Qty | Unit Cost | Total Cost | Supplier |
|------|-------------|-----|-----------|------------|----------|
| LoRa Antenna | 868MHz 3dBi | 1 | $5.50 | $5.50 | Taoglas |
| SMA Connector | U.FL to SMA | 1 | $1.20 | $1.20 | Molex |
| RF Shield | EMI Protection | 1 | $2.80 | $2.80 | Laird |

### Display & Interface
| Part | Description | Qty | Unit Cost | Total Cost | Supplier |
|------|-------------|-----|-----------|------------|----------|
| OLED Display | 128x64 SSD1306 | 1 | $7.20 | $7.20 | Adafruit |
| LED Indicator | RGB LED | 1 | $0.60 | $0.60 | Kingbright |
| Push Button | IP67 Sealed | 1 | $1.80 | $1.80 | E-Switch |

### Connectors & Wiring
| Part | Description | Qty | Unit Cost | Total Cost | Supplier |
|------|-------------|-----|-----------|------------|----------|
| Wire Harness | Silicone Cable Set | 1 | $8.00 | $8.00 | Custom |
| Connectors | Waterproof JST | 10 | $0.40 | $4.00 | JST |
| Terminal Blocks | 5.08mm Pitch | 4 | $0.80 | $3.20 | Phoenix |
| Heat Shrink | 3:1 Ratio | 1 | $2.50 | $2.50 | 3M |

### Protection & Safety
| Part | Description | Qty | Unit Cost | Total Cost | Supplier |
|------|-------------|-----|-----------|------------|----------|
| TVS Diode | ESD Protection | 2 | $0.30 | $0.60 | Littelfuse |
| Fuse Holder | PTC Resettable | 2 | $0.90 | $1.80 | Bourns |
| Conformal Coating | PCB Protection | 1 | $5.00 | $5.00 | MG Chemicals |
| Desiccant Pack | Moisture Absorber | 2 | $0.25 | $0.50 | Desiccant |

## 💰 Cost Summary

### Per Node Cost Breakdown
- **Core Components**: $41.70 (47%)
- **Power System**: $38.30 (43%)
- **Sensors**: $95.20 (108%)
- **Communication**: $9.50 (11%)
- **Display & Interface**: $9.60 (11%)
- **Connectors & Wiring**: $17.70 (20%)
- **Protection & Safety**: $7.90 (9%)

**Total Hardware Cost per Node: $219.90**

### Volume Pricing (1000+ units)
| Component | Current Cost | Volume Cost | Savings |
|-----------|--------------|--------------|---------|
| ESP32-WROOM-32 | $6.50 | $4.80 | $1.70 |
| SX1276 | $8.20 | $6.50 | $1.70 |
| PCB | $12.00 | $8.00 | $4.00 |
| Enclosure | $15.00 | $11.00 | $4.00 |
| NPK Sensor | $28.00 | $22.00 | $6.00 |
| pH Sensor | $45.00 | $35.00 | $10.00 |

**Volume Cost per Node: $168.90**

## 🏭 Manufacturing Specifications

### PCB Specifications
- **Layers**: 4
- **Material**: FR4 TG170
- **Thickness**: 1.6mm
- **Copper Weight**: 1oz
- **Surface Finish**: ENIG
- **Min Trace Width**: 6mil
- **Min Via Size**: 12mil
- **Panel Size**: 100x80mm (4 nodes per panel)

### Assembly Requirements
- **SMT**: Pick & Place
- **Through-Hole**: Manual assembly
- **Testing**: Automated test fixture
- **Programming**: ISP programming
- **Calibration**: Sensor calibration station

### Quality Control
- **Incoming Inspection**: 100% component verification
- **In-Process Testing**: AOI, functional testing
- **Final Testing**: Burn-in test, environmental test
- **Certification**: CE, FCC, RoHS compliance

## 📦 Packaging & Logistics

### Individual Node Package
- **Box**: Custom cardboard with foam insert
- **Weight**: 450g
- **Dimensions**: 150x120x80mm
- **Accessories**: Mounting hardware, quick start guide

### Bulk Packaging
- **Master Carton**: 20 nodes per carton
- **Pallet**: 200 nodes per pallet
- **Shipping**: DDP terms, worldwide distribution

## 🔧 Tooling & Setup Costs

### One-Time Costs
| Item | Cost | Notes |
|------|------|-------|
| PCB Tooling | $2,500 | 4-layer panel |
| Injection Mold | $8,000 | Enclosure mold |
| Test Fixtures | $3,500 | Automated testing |
| Programming Setup | $1,200 | ISP programming |
| Calibration Station | $4,000 | Sensor calibration |
| **Total Setup** | **$19,200** | |

### Recurring Costs
| Item | Cost per Month | Notes |
|------|----------------|-------|
| PCB Production | $15,000 | 1000 nodes/month |
| Component Procurement | $120,000 | Volume purchasing |
| Assembly Labor | $25,000 | Contract manufacturing |
| Quality Control | $8,000 | Testing & inspection |
| **Total Monthly** | **$168,000** | |

## 💡 Cost Optimization Strategies

### Design for Cost Reduction
1. **Component Consolidation**: Combine sensors where possible
2. **PCB Optimization**: Reduce layers, optimize panel layout
3. **Alternative Components**: Source cheaper equivalents with same specs
4. **Volume Negotiation**: Leverage high-volume purchasing power

### Manufacturing Efficiency
1. **Automation**: Increase pick & place utilization
2. **Lean Manufacturing**: Reduce waste, improve flow
3. **Supply Chain**: Local sourcing, reduced logistics
4. **Quality**: Reduce rework, improve first-pass yield

### Target Cost Roadmap
- **Phase 1** (Current): $219.90 per node
- **Phase 2** (6 months): $189.90 per node
- **Phase 3** (12 months): $159.90 per node
- **Phase 4** (18 months): $139.90 per node

---

*All prices are USD and subject to market fluctuations. Volume pricing available for orders over 1000 units.*
