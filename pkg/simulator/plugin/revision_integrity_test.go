package plugin

import (
	simontype "github.com/hkust-adsl/kubernetes-scheduler-simulator/pkg/type"
	"github.com/hkust-adsl/kubernetes-scheduler-simulator/pkg/utils"
	"testing"
)

func TestRevisionIntegrity(t *testing.T) {
	n := simontype.NodeResource{NodeName: "n", MilliCpuCapacity: 100000, MilliCpuLeft: 100000, GpuNumber: 4, MilliGpuLeftList: []int64{1000, 1000, 1000, 1000}, GpuType: "A10"}
	p := simontype.PodResource{MilliCpu: 4000, GpuNumber: 2, MilliGpu: 1000}
	c := LegacyRevisionConfig()
	c.Tier = false
	c.Ceiling = false
	c.Lookahead = false
	c.CPUNodeBonus = false
	low := configuredRevisionScore(n, p, c, 0, "")
	c.Ceiling = true
	c.CeilingValue = .4
	if configuredRevisionScore(n, p, c, 0, "") >= low {
		t.Fatal("ceiling failed")
	}
	c.Ceiling = false
	c.Tier = true
	if configuredRevisionScore(n, p, c, 0, "T4") >= low {
		t.Fatal("soft tier failed")
	}
	c.Tier = false
	c.GPUWeight = .5
	c.CPUWeight = .3
	c.MemoryWeight = .2
	if configuredRevisionScore(n, p, c, .8, "") <= configuredRevisionScore(n, p, c, .1, "") {
		t.Fatal("memory ranking failed")
	}
	c = LegacyRevisionConfig()
	c.Tier = false
	c.Ceiling = false
	c.Lookahead = false
	p.GpuNumber = 4
	base := configuredRevisionScore(n, p, c, 0, "")
	c.Lookahead = true
	if configuredRevisionScore(n, p, c, 0, "") <= base {
		t.Fatal("exact fit bonus failed")
	}
	p.GpuNumber = 0
	p.MilliGpu = 0
	n.GpuNumber = 0
	n.MilliGpuLeftList = nil
	c.CPUNodeBonus = false
	without := configuredRevisionScore(n, p, c, 0, "")
	c.CPUNodeBonus = true
	if configuredRevisionScore(n, p, c, 0, "") < without {
		t.Fatal("CPU node bonus")
	}
	c.GPUWeight = .8
	if c.Validate() == nil {
		t.Fatal("invalid weights accepted")
	}
}
func TestRevisionFGDWholeAndFractional(t *testing.T) {
	n := simontype.NodeResource{NodeName: "n", MilliCpuCapacity: 100000, MilliCpuLeft: 100000, GpuNumber: 4, MilliGpuLeftList: []int64{1000, 1000, 1000, 1000}}
	p := simontype.PodResource{MilliCpu: 4000, GpuNumber: 4, MilliGpu: 1000}
	probes := simontype.TargetPodList{{TargetPodResource: p, Percentage: 1}}
	_, ids := calculateGpuShareFragExtendScore(n, p, &probes)
	if ids != "0-1-2-3" {
		t.Fatalf("whole GPU IDs: %s", ids)
	}
	next, err := n.Sub(p)
	if err != nil || utils.GetGpuMilliLeftTotal(next) != 0 || next.MilliCpuLeft != 96000 {
		t.Fatal("whole GPU conservation")
	}
	p.GpuNumber = 1
	p.MilliGpu = 250
	_, ids = calculateGpuShareFragExtendScore(n, p, &probes)
	if ids == "" {
		t.Fatal("fractional FGD allocation missing")
	}
	next, err = n.Sub(p)
	if err != nil || utils.GetGpuMilliLeftTotal(next) != 3750 {
		t.Fatal("fractional conservation")
	}
}
