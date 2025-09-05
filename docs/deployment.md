# Deployment Guide

## Overview
This guide covers deployment options for the Financial Data Lake Platform in various environments.

## Prerequisites
- Docker and Docker Compose
- Python 3.11+
- uv package manager
- 8GB+ RAM recommended
- 50GB+ storage for data

## Local Development Deployment

### 1. Environment Setup
```bash
# Clone repository
git clone <repository-url>
cd financial-data-lake-platform

# Install dependencies
uv sync

# Configure environment
cp .env.example .env
# Edit .env with your API keys and settings
```

### 2. Start Infrastructure Services
```bash
# Start all infrastructure services
docker-compose up -d

# Check service health
docker-compose ps
```

### 3. Initialize Data Lake
```bash
# Run database migrations
uv run python scripts/init_database.py

# Initialize data lake structure
uv run python scripts/init_data_lake.py
```

### 4. Start Application
```bash
# Start API server
uv run uvicorn src.api.main:app --reload --host 0.0.0.0 --port 8000

# Start background workers (optional)
uv run celery -A src.processing.celery_app worker --loglevel=info
```

### 5. Verify Deployment
```bash
# Test API health
curl http://localhost:8000/health

# Check service dashboards
# - API Docs: http://localhost:8000/docs
# - Grafana: http://localhost:3000 (admin/admin123)
# - Kafka UI: http://localhost:8080
# - Airflow: http://localhost:8081 (admin/admin123)
```

## Production Deployment

### Docker Swarm Deployment

1. **Prepare Production Configuration**
```bash
# Create production environment file
cp .env.example .env.prod

# Configure production settings
# - Set strong passwords
# - Configure external databases
# - Set up SSL certificates
# - Configure monitoring endpoints
```

2. **Deploy with Docker Swarm**
```bash
# Initialize swarm
docker swarm init

# Deploy stack
docker stack deploy -c docker-compose.prod.yml financial-data-lake

# Check deployment
docker service ls
```

### Kubernetes Deployment

1. **Prepare Kubernetes Manifests**
```yaml
# k8s/namespace.yaml
apiVersion: v1
kind: Namespace
metadata:
  name: financial-data-lake
```

2. **Deploy to Kubernetes**
```bash
# Apply manifests
kubectl apply -f k8s/

# Check deployment status
kubectl get pods -n financial-data-lake
kubectl get services -n financial-data-lake
```

3. **Configure Ingress**
```yaml
# k8s/ingress.yaml
apiVersion: networking.k8s.io/v1
kind: Ingress
metadata:
  name: financial-data-lake-ingress
  namespace: financial-data-lake
spec:
  rules:
  - host: api.financial-data-lake.com
    http:
      paths:
      - path: /
        pathType: Prefix
        backend:
          service:
            name: api-service
            port:
              number: 8000
```

### AWS Deployment

1. **ECS Deployment**
```bash
# Build and push Docker images
aws ecr get-login-password --region us-east-1 | docker login --username AWS --password-stdin <account>.dkr.ecr.us-east-1.amazonaws.com

docker build -t financial-data-lake-api .
docker tag financial-data-lake-api:latest <account>.dkr.ecr.us-east-1.amazonaws.com/financial-data-lake-api:latest
docker push <account>.dkr.ecr.us-east-1.amazonaws.com/financial-data-lake-api:latest

# Deploy with ECS CLI or CloudFormation
ecs-cli up --cluster-config financial-data-lake
```

2. **RDS Configuration**
```bash
# Create RDS PostgreSQL instance
aws rds create-db-instance \
  --db-instance-identifier financial-data-lake-db \
  --db-instance-class db.t3.medium \
  --engine postgres \
  --master-username postgres \
  --master-user-password <secure-password> \
  --allocated-storage 100
```

3. **S3 Data Lake Setup**
```bash
# Create S3 buckets
aws s3 mb s3://financial-data-lake-raw
aws s3 mb s3://financial-data-lake-curated
aws s3 mb s3://financial-data-lake-analytics

# Set up bucket policies and lifecycle rules
aws s3api put-bucket-lifecycle-configuration \
  --bucket financial-data-lake-raw \
  --lifecycle-configuration file://s3-lifecycle.json
```

## Monitoring and Observability

### Prometheus Configuration
```yaml
# prometheus.yml
global:
  scrape_interval: 15s

scrape_configs:
  - job_name: 'financial-data-lake-api'
    static_configs:
      - targets: ['api:8000']
    metrics_path: '/metrics'
```

### Grafana Dashboards
- Import dashboard JSON files from `config/grafana/dashboards/`
- Configure data sources for Prometheus and PostgreSQL
- Set up alerting rules for critical metrics

### Logging Configuration
```yaml
# fluent-bit.conf
[INPUT]
    Name tail
    Path /var/log/financial-data-lake/*.log
    Parser json

[OUTPUT]
    Name elasticsearch
    Host elasticsearch
    Port 9200
    Index financial-data-lake
```

## Security Considerations

### 1. API Security
- Enable HTTPS in production
- Implement JWT authentication
- Set up rate limiting
- Configure CORS properly

### 2. Database Security
- Use strong passwords
- Enable SSL/TLS connections
- Configure firewall rules
- Regular security updates

### 3. Infrastructure Security
- Use private networks
- Enable encryption at rest
- Set up VPN access
- Implement IAM roles and policies

## Scaling Considerations

### Horizontal Scaling
- Deploy multiple API instances behind a load balancer
- Use Redis for session management
- Implement database read replicas
- Scale Kafka partitions for increased throughput

### Vertical Scaling
- Monitor resource usage and scale instance sizes
- Optimize database configuration
- Tune JVM settings for Kafka
- Configure appropriate memory limits

## Backup and Recovery

### Database Backups
```bash
# Automated PostgreSQL backups
pg_dump -h localhost -U postgres financial_data_lake > backup_$(date +%Y%m%d).sql

# Restore from backup
psql -h localhost -U postgres financial_data_lake < backup_20240115.sql
```

### Data Lake Backups
```bash
# Sync to backup bucket
aws s3 sync s3://financial-data-lake-raw s3://financial-data-lake-backup-raw

# Cross-region replication
aws s3api put-bucket-replication \
  --bucket financial-data-lake-raw \
  --replication-configuration file://replication.json
```

## Performance Optimization

### Database Optimization
- Create appropriate indexes
- Configure connection pooling
- Optimize query performance
- Monitor slow queries

### Data Lake Optimization
- Use columnar storage (Parquet)
- Implement data partitioning
- Configure compression
- Optimize file sizes

### API Optimization
- Implement response caching
- Use async/await for I/O operations
- Configure connection limits
- Monitor response times

## Troubleshooting

### Common Issues

1. **Service Connection Errors**
```bash
# Check service logs
docker-compose logs api
docker-compose logs postgres

# Test connectivity
curl http://localhost:8000/health
```

2. **Database Connection Issues**
```bash
# Check PostgreSQL status
docker-compose exec postgres pg_isready

# Test connection
psql -h localhost -U postgres -d financial_data_lake
```

3. **Data Ingestion Failures**
```bash
# Check ingestion logs
grep "ERROR" logs/ingestion.log

# Verify API keys
curl "https://api.example.com/test" -H "Authorization: Bearer $API_KEY"
```

### Performance Issues
- Monitor resource usage with `docker stats`
- Check database performance with `pg_stat_activity`
- Analyze API response times in Grafana
- Review data pipeline metrics in Airflow

## Maintenance

### Regular Tasks
- Update dependencies monthly
- Rotate API keys quarterly
- Review and clean old data
- Monitor and optimize performance
- Update security patches

### Health Checks
- Monitor service availability
- Check data quality metrics
- Verify backup processes
- Test disaster recovery procedures