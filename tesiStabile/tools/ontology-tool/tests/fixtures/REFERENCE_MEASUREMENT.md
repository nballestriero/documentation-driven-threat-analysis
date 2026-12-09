# Test fixture — independent measurement domain

Test-only vocabulary; not part of the production ontology. Adding this source to CORE is sufficient to make the comparator recognize a new reference.

```yaml ddta-namespace
module: measurement
prefix: meas
namespace: https://example.org/ddta/measurement#
```

```yaml ddta-ontology
record: named-individuals
module: measurement
status: approved
class: ddta:ContentType
individuals:
  - iri: meas:TemperatureReading
    label: {en: Temperature reading, it: Lettura temperatura}
  - iri: meas:PressureReading
    label: {en: Pressure reading, it: Lettura pressione}
  - iri: meas:CalibratedTemperatureReading
    label: {en: Calibrated temperature reading, it: Lettura temperatura calibrata}
    objectAssertions:
      - property: ddta:specializesContentType
        target: meas:TemperatureReading
```

```yaml ddta-ontology
record: named-individuals
module: measurement
status: approved
class: ddta:FunctionType
individuals:
  - iri: meas:TemperatureMeasurement
    label: {en: Temperature measurement, it: Misurazione temperatura}
    objectAssertions:
      - property: ddta:hasReferenceOutputContract
        target: meas:ReferenceOutput
```

```yaml ddta-ontology
record: named-individuals
module: measurement
status: approved
class: ddta:Contract
individuals:
  - iri: meas:ReferenceOutput
    label: {en: Reference output, it: Output di riferimento}
    objectAssertions:
      - property: ddta:hasContractElement
        target: meas:ReferenceReading
```

```yaml ddta-ontology
record: named-individuals
module: measurement
status: approved
class: ddta:ContractElement
individuals:
  - iri: meas:ReferenceReading
    label: {en: Reference reading, it: Lettura di riferimento}
    objectAssertions:
      - property: ddta:hasContentType
        target: meas:TemperatureReading
    datatypeAssertions:
      - property: ddta:minOccurs
        value: 1
      - property: ddta:maxOccurs
        value: 1
```
