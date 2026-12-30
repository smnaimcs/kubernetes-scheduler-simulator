package plugin

import (
	"encoding/csv"
	"os"
	"strconv"
	"sync"
)

// Decision-score CSV trace. Enabled by SIMON_DECISION_TRACE (a file path).
// When the variable is unset or empty, InitDecisionTrace, TraceScore, and
// CloseDecisionTrace are no-ops.

var (
	decisionTraceMu sync.Mutex
	decisionTraceF  *os.File
	decisionTraceW  *csv.Writer
)

var decisionTraceHeader = []string{
	"podName",
	"nodeName",
	"podGpu",
	"podMilliCpu",
	"sGpu",
	"sCpu",
	"base",
	"mTier",
	"ceilingActive",
	"lookAheadMult",
	"rawScore",
	"intScore",
}

func init() {
	InitDecisionTrace(os.Getenv("SIMON_DECISION_TRACE"))
}

// InitDecisionTrace opens path, truncates it, and writes the CSV header.
// An empty path leaves tracing disabled.
func InitDecisionTrace(path string) {
	if path == "" {
		return
	}

	decisionTraceMu.Lock()
	defer decisionTraceMu.Unlock()

	closeDecisionTraceLocked()

	f, err := os.Create(path)
	if err != nil {
		return
	}
	w := csv.NewWriter(f)
	if err := w.Write(decisionTraceHeader); err != nil {
		_ = f.Close()
		return
	}
	w.Flush()
	if err := w.Error(); err != nil {
		_ = f.Close()
		return
	}
	decisionTraceF = f
	decisionTraceW = w
}

// TraceScore appends one scoring row. It does nothing when tracing is off.
func TraceScore(podName, nodeName string, podGpu int64, podMilliCpu int64, sGpu, sCpu, base, mTier float64, ceilingActive bool, lookAheadMult, rawScore float64, intScore int64) {
	decisionTraceMu.Lock()
	defer decisionTraceMu.Unlock()
	if decisionTraceW == nil {
		return
	}
	row := []string{
		podName,
		nodeName,
		strconv.FormatInt(podGpu, 10),
		strconv.FormatInt(podMilliCpu, 10),
		formatFloat(sGpu),
		formatFloat(sCpu),
		formatFloat(base),
		formatFloat(mTier),
		strconv.FormatBool(ceilingActive),
		formatFloat(lookAheadMult),
		formatFloat(rawScore),
		strconv.FormatInt(intScore, 10),
	}
	_ = decisionTraceW.Write(row)
	decisionTraceW.Flush()
}

// CloseDecisionTrace flushes and closes the trace file. Safe when uninitialized.
func CloseDecisionTrace() {
	decisionTraceMu.Lock()
	defer decisionTraceMu.Unlock()
	closeDecisionTraceLocked()
}

func closeDecisionTraceLocked() {
	if decisionTraceW == nil {
		return
	}
	decisionTraceW.Flush()
	_ = decisionTraceF.Close()
	decisionTraceF = nil
	decisionTraceW = nil
}

func formatFloat(v float64) string {
	return strconv.FormatFloat(v, 'g', -1, 64)
}
