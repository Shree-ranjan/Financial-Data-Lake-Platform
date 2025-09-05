# 🐳 Kafka Troubleshooting Guide

This guide helps you resolve common Kafka issues in your Financial Data Lake Platform.

## 🎯 Common Kafka Issues and Solutions

### 1. Kafka UI 500 Internal Server Error

**Problem**: Kafka UI shows "500 Internal Server Error" with "Error while creating AdminClient for Cluster local"

**Cause**: Kafka broker not running or misconfigured Confluent dependencies

**Solution**:
1. Check if Kafka service is running:
   ```bash
   docker-compose ps | Select-String kafka
   ```

2. If Kafka isn't running, check logs:
   ```bash
   docker-compose logs kafka
   ```

3. Common fix - Remove Confluent-specific configurations:
   In `docker-compose.yml`, remove these environment variables from Kafka service:
   ```yaml
   KAFKA_METRIC_REPORTERS: io.confluent.metrics.reporter.ConfluentMetricsReporter
   KAFKA_CONFLUENT_METRICS_REPORTER_BOOTSTRAP_SERVERS: kafka:29092
   KAFKA_CONFLUENT_METRICS_REPORTER_TOPIC_REPLICAS: 1
   KAFKA_CONFLUENT_METRICS_ENABLE: 'true'
   KAFKA_CONFLUENT_SUPPORT_CUSTOMER_ID: anonymous
   ```

4. Restart services:
   ```bash
   docker-compose down
   docker-compose up -d
   ```

### 2. Connection Refused Errors

**Problem**: "Connection to node -1 could not be established"

**Cause**: Incorrect bootstrap server configuration

**Solution**:
1. For internal Docker connections, use: `kafka:29092`
2. For external connections, use: `localhost:9092`

Example:
```bash
# From inside Kafka container (internal)
docker-compose exec kafka kafka-topics --bootstrap-server kafka:29092 --list

# From host machine (external)
docker-compose exec kafka kafka-topics --bootstrap-server localhost:9092 --list
```

### 3. Topic Creation Failures

**Problem**: "Error while creating topic"

**Cause**: Kafka broker not ready or incorrect replication factor

**Solution**:
1. Wait for Kafka to be fully started (check health status)
2. Use appropriate replication factor (1 for single broker setup):
   ```bash
   docker-compose exec kafka kafka-topics --bootstrap-server kafka:29092 --create --topic my-topic --partitions 3 --replication-factor 1
   ```

## 🔧 Kafka Service Management

### Check Service Status
```bash
docker-compose ps | Select-String kafka
```

### View Kafka Logs
```bash
docker-compose logs kafka
docker-compose logs kafka-ui
```

### Restart Kafka Services
```bash
docker-compose restart kafka kafka-ui
```

### Complete Service Reset
```bash
docker-compose down
docker-compose up -d
```

## 📊 Testing Kafka Functionality

### Create a Test Topic
```bash
docker-compose exec kafka kafka-topics --bootstrap-server kafka:29092 --create --topic test-topic --partitions 1 --replication-factor 1
```

### List All Topics
```bash
docker-compose exec kafka kafka-topics --bootstrap-server kafka:29092 --list
```

### Send Test Message
```bash
echo "Hello Kafka" | docker-compose exec -T kafka kafka-console-producer --bootstrap-server kafka:29092 --topic test-topic
```

### Read Test Message
```bash
docker-compose exec kafka kafka-console-consumer --bootstrap-server kafka:29092 --topic test-topic --from-beginning --max-messages 1
```

## 🌐 Network Configuration

### Kafka Listeners Configuration
The Kafka service is configured with two listeners:
- **Internal**: `kafka:29092` (for Docker containers)
- **External**: `localhost:9092` (for host machine)

### Port Mappings
- **9092**: External access to Kafka
- **9094**: Additional Kafka port
- **8082**: Kafka UI web interface
- **2181**: Zookeeper (for Kafka coordination)

## 🛡️ Security Considerations

### Authentication
- Current setup has no authentication (development only)
- For production, enable SASL/SSL authentication

### Network Security
- Services are isolated in Docker network
- Only necessary ports are exposed externally

## 🚀 Performance Tuning

### Memory Settings
Adjust Kafka heap size if needed:
```yaml
environment:
  KAFKA_HEAP_OPTS: "-Xmx1G -Xms1G"
```

### Log Retention
Configure log retention policies:
```yaml
environment:
  KAFKA_LOG_RETENTION_HOURS: 168  # 7 days
  KAFKA_LOG_RETENTION_BYTES: 1073741824  # 1GB
```

## 📚 Useful Commands

### Health Check
```bash
docker-compose exec kafka kafka-broker-api-versions --bootstrap-server kafka:29092
```

### Cluster Information
```bash
docker-compose exec kafka kafka-configs --bootstrap-server kafka:29092 --entity-type brokers --entity-name 1 --describe
```

### Consumer Groups
```bash
docker-compose exec kafka kafka-consumer-groups --bootstrap-server kafka:29092 --list
```

## ⚠️ Warning Signs

### Kafka Not Starting
- Check for "ClassNotFoundException" errors (remove Confluent dependencies)
- Verify port conflicts (change ports if needed)
- Ensure sufficient system resources

### Kafka UI Issues
- Verify Kafka broker is accessible
- Check Kafka UI configuration in docker-compose.yml
- Ensure correct bootstrap server address

## 🎯 Quick Fix Checklist

1. ✅ Remove Confluent-specific configurations from Kafka service
2. ✅ Verify Kafka is running: `docker-compose ps | Select-String kafka`
3. ✅ Check Kafka logs for errors: `docker-compose logs kafka`
4. ✅ Restart services if configuration changed
5. ✅ Test connection: `docker-compose exec kafka kafka-topics --bootstrap-server kafka:29092 --list`
6. ✅ Access Kafka UI at http://localhost:8082

---

**🎉 Your Kafka services should now be running smoothly!**