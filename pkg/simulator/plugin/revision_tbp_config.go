package plugin

import (
	"fmt"
	simontype "github.com/hkust-adsl/kubernetes-scheduler-simulator/pkg/type"
	"math"
)

// RevisionTBPConfig controls independent mechanisms. Memory comes from NodeInfo,
// not from fabricated extensions to the upstream FGD resource model.
type RevisionTBPConfig struct {
	GPUWeight    float64 `json:"gpuWeight"`
	CPUWeight    float64 `json:"cpuWeight"`
	MemoryWeight float64 `json:"memoryWeight"`
	Tier         bool    `json:"tier"`
	Ceiling      bool    `json:"ceiling"`
	Lookahead    bool    `json:"lookahead"`
	CPUNodeBonus bool    `json:"cpuNodeBonus"`
	CeilingValue float64 `json:"ceilingValue"`
	Penalty      float64 `json:"penalty"`
	Activation   int     `json:"activation"`
	Remainder    int     `json:"remainder"`
}

func LegacyRevisionConfig() RevisionTBPConfig {
	return RevisionTBPConfig{.625, .375, 0, true, true, true, true, .85, .40, 4, 4}
}
func (c RevisionTBPConfig) Validate() error {
	vals := []float64{c.GPUWeight, c.CPUWeight, c.MemoryWeight, c.CeilingValue, c.Penalty}
	for _, v := range vals {
		if math.IsNaN(v) || math.IsInf(v, 0) || v < 0 || v > 1 {
			return fmt.Errorf("invalid parameter %v", v)
		}
	}
	if math.Abs(c.GPUWeight+c.CPUWeight+c.MemoryWeight-1) > 1e-9 || c.Activation < 1 || c.Remainder < 1 || c.CeilingValue == 0 {
		return fmt.Errorf("weights must sum to one; positive threshold and remainder required")
	}
	return nil
}
func configuredRevisionScore(n simontype.NodeResource, p simontype.PodResource, c RevisionTBPConfig, mem float64, preference string) int64 {
	if p.GpuNumber > 0 && p.MilliGpu != 1000 {
		return 0
	} // unsupported, never call exclusive allocation on sharing experiments
	gpu, cpu := 0.0, 0.0
	if n.GpuNumber > 0 {
		gpu = float64(n.GpuNumber-numFreeGpus(n)+p.GpuNumber) / float64(n.GpuNumber)
	}
	if n.MilliCpuCapacity > 0 {
		cpu = float64(n.MilliCpuCapacity-n.MilliCpuLeft+p.MilliCpu) / float64(n.MilliCpuCapacity)
	}
	base := c.GPUWeight*gpu + c.CPUWeight*cpu + c.MemoryWeight*mem
	if p.GpuNumber == 0 {
		base = 1 - cpu
		if c.CPUNodeBonus && n.GpuNumber == 0 {
			base *= 1.5
		}
	}
	if c.Tier {
		pt, pk := simontype.GpuTypeToTier(preference)
		nt, nk := simontype.GpuTypeToTier(n.GpuType)
		base *= simontype.TierMultiplier(pt, nt, pk, nk)
	}
	if c.Ceiling && math.Max(math.Max(gpu, cpu), mem) > c.CeilingValue {
		base *= c.Penalty
	}
	if c.Lookahead && p.GpuNumber >= c.Activation {
		r := numFreeGpus(n) - p.GpuNumber
		if r < 0 {
			return 0
		}
		if r == 0 {
			base *= 1.15
		} else if r%c.Remainder == 0 {
			base *= 1.10
		} else {
			base *= .90
		}
	}
	return int64(math.Max(0, math.Min(100, math.Round(base*100))))
}
