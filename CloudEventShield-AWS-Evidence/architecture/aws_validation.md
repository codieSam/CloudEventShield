# CloudEventShield AWS EC2 Validation

## Deployment Environment

- Cloud provider: Amazon Web Services (AWS)
- Region: Europe (London), eu-west-2
- Instance type: t3.small
- Operating system: Ubuntu 24.04 LTS
- Container platform: Docker
- Python version: 3.11
- Docker CPU limit: 1 CPU
- Docker memory limit: 512 MiB

## Experimental Execution

The CloudEventShield prototype was deployed and executed
inside a Docker container hosted on AWS EC2.

The main experimental dataset contained 90 records,
representing three processing configurations across
six flooding intensities and five random seeds.

## Monitored Benchmark

- Completed batches: 25
- Experimental runs per batch: 90
- Total experimental runs: 2250
- Elapsed time: 61.94 seconds
- Resource samples collected: 19

## Resource Measurements

- Average CPU usage: 95.21%
- Maximum sampled CPU usage: 107.81%
- Average memory usage: 30.12 MiB
- Maximum sampled memory usage: 43.14 MiB
- Average memory limit utilisation: 5.88%

## Interpretation

The results demonstrate that the simulated event-processing
prototype can execute in an AWS-hosted Docker environment
with a one-CPU quota and a 512 MiB memory limit.

The observed average memory consumption was substantially
below the configured memory limit.

CPU and memory statistics represent sampled Docker
measurements rather than guaranteed absolute peaks.

The experiment uses synthetic security events and simulated
event-processing latency. It does not constitute a live
intrusion detection deployment.

## Evidence Files

- results/experiments/multi_scenario_metrics.csv
- results/resource_validation/aws_resource_measurements.csv
