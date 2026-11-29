"""Run the full plate pipeline once and print what each plate did."""
import cold_fold_engine as cf

summary = cf.CosmogenicEngine().run_to_completion()
print(f"cold_fold_engine {cf.__version__}")
print(f"final state : {summary['final_state']}")
print(f"sealed at   : {summary['state']['band_id']} ({summary['state']['band_name']})")
print(f"outcomes    : {summary['statuses']}")
print(f"digest      : {summary['digest']}")
assert summary["final_state"] == "COMPLETE"
