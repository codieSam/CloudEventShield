
# CloudEventShield — System Architecture and Design

## 1. Introduction

CloudEventShield is a lightweight, cloud-based security-event processing prototype designed to evaluate the effectiveness of rate limiting in priority-aware event processing under simulated flooding attacks.

The system will be implemented in Python and evaluated in a resource-constrained Linux cloud environment.

The primary objective is to investigate whether combining priority-aware scheduling with per-source token-bucket rate limiting improves the retention and timely processing of legitimate critical security events compared with FIFO and priority-only processing.

## 2. Research Question

To what extent can lightweight rate limiting improve the reliability of priority-aware security-event processing under simulated flooding attacks in a resource-constrained cloud environment?

## 3. System Architecture

The system consists of six principal components:

1. Synthetic Security Event Generator
2. Event Ingestion and Classification
3. Event Scheduling and Queue Management
4. Per-Source Token-Bucket Rate Limiter
5. Rule-Based Security Event Detector
6. Metrics Collection and Evaluation

### 3.1 Synthetic Security Event Generator

The generator produces reproducible synthetic security-event workloads containing:

- Normal legitimate events
- Legitimate critical security events
- Adversarial flooding events

Each event includes a unique identifier, source identifier, arrival timestamp, event type and ground-truth category.

The ground-truth category is reserved for evaluation and must not be used to determine scheduling priority or rate-limiting decisions.

The generator will support configurable workload intensity, flooding intensity and random seeds.

### 3.2 Event Ingestion and Classification

The ingestion component receives events in arrival-time order and validates their structure.

A deterministic classification policy assigns event priority using observable event attributes, such as event type.

The classification policy must not use ground-truth labels.

The same classification rules will be applied across all experimental configurations.

### 3.3 Event Scheduling and Queue Management

The system will implement three configurations.

#### Configuration A — FIFO Baseline

Events are processed in arrival order without priority-aware scheduling or rate limiting.

A bounded queue limits the number of events waiting for processing.

Events arriving when the queue is full are dropped.

#### Configuration B — Priority-Aware Processing

Events are scheduled according to their assigned priority.

Higher-priority events are selected before lower-priority events waiting in the queue.

The queue capacity and processing resources remain equivalent to Configuration A.

No source-aware rate limiting is applied.

#### Configuration C — Priority-Aware Processing with Rate Limiting

Configuration C uses the same priority-aware scheduling policy as Configuration B.

A lightweight per-source token-bucket rate limiter controls event admission before queue insertion.

Each source has a token bucket with configurable refill rate and capacity.

Events that exceed the configured admission allowance are rejected.

This configuration is intended to reduce queue saturation caused by flooding sources while preserving legitimate critical-event processing.

### 3.4 Rule-Based Detection

A fixed rule-based detection component processes admitted events.

Detection rules remain unchanged across all configurations to ensure fair comparison.

Detection effectiveness will be evaluated using the known synthetic ground-truth labels.

### 3.5 Metrics Collection

The system records event-level outcomes, including:

- Event arrival and processing timestamps
- Scheduling priority
- Processing or drop status
- Queue overflow drops
- Rate-limit rejections
- Event processing latency
- Ground-truth category for offline evaluation

The evaluation will calculate:

- Legitimate critical-event retention rate
- Event loss rate by category
- Legitimate-event rejection rate
- Detection effectiveness
- Median and 95th-percentile latency
- Processing throughput
- CPU utilisation
- Memory utilisation

## 4. Experimental Design

Three configurations will be evaluated using equivalent input workloads, processing rules, queue capacities and resource constraints.

Experiments will include:

1. Normal workload without flooding
2. Increasing event arrival rates
3. Simulated adversarial flooding
4. Different flooding intensities and source distributions

Each scenario will be repeated using documented random seeds.

The experimental evaluation will examine whether Configuration C improves legitimate critical-event retention compared with Configurations A and B, and whether this introduces additional latency or legitimate-event rejection.

## 5. Resource-Constrained Cloud Environment

The prototype will be deployed to a Linux cloud virtual machine with documented CPU and memory constraints.

The operating system, Python version, virtual machine specifications and resource limits will be recorded.

Equivalent resource allocations will be used for all configurations.

## 6. Reproducibility and Testing

The project will use:

- Version-controlled Python source code
- Configurable experiment parameters
- Deterministic random seeds
- Automated unit and integration tests
- Structured experiment results
- Documented execution instructions

All experiments will be designed to support repeatable comparison and independent verification.

## 7. Scope and Limitations

CloudEventShield is a research prototype rather than a production intrusion detection platform.

It uses synthetic security-event workloads and a fixed rule-based detector.

The primary contribution is an experimental evaluation of lightweight rate limiting and priority-aware event processing under constrained resources, rather than the invention of a new detection algorithm.

Findings will be interpreted within the limitations of the workload model, threat assumptions and cloud environment.
