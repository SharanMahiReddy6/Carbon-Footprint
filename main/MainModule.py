from datetime import datetime
from decimal import Decimal, InvalidOperation
import os
import sys

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from dao.ActivityLogServiceImpl import ActivityLogServiceImpl
from dao.ActivityRecordServiceImpl import ActivityRecordServiceImpl
from dao.ActivityTypeServiceImpl import ActivityTypeServiceImpl
from dao.EmissionFactorServiceImpl import EmissionFactorServiceImpl
from dao.FacilityServiceImpl import FacilityServiceImpl
from dao.InitiativeServiceImpl import InitiativeServiceImpl
from dao.ReductionTargetServiceImpl import ReductionTargetServiceImpl
from entity.ActivityRecord import ActivityRecord
from entity.ActivityType import ActivityType
from entity.EmissionFactor import EmissionFactor
from entity.Facility import Facility
from entity.Initiative import Initiative
from entity.ReductionTarget import ReductionTarget
from exception.CarbonTrackerException import CarbonTrackerException
from exception.DatabaseConnectionException import DatabaseConnectionException
from exception.ValidationException import ValidationException
from util.DBConnUtil import DBConnUtil
from util.MongoConnUtil import MongoConnUtil


class MainModule:
    """Menu-driven console application for Carbon Footprint and ESG Reporting Tracker."""

    ROLES = {
        "1": "Data Entry Clerk",
        "2": "Sustainability Analyst",
        "3": "Verifier",
    }

    def __init__(self):
        self.current_user = "clerk_ananya"
        self.current_role = "Data Entry Clerk"
        self.activity_log_service = ActivityLogServiceImpl()
        self.facility_service = None
        self.activity_type_service = None
        self.emission_factor_service = None
        self.activity_record_service = None
        self.reduction_target_service = None
        self.initiative_service = None

    def _init_services(self):
        """Initialize SQL DAO services using shared DBConnUtil connection."""
        conn = DBConnUtil.get_connection()
        self.facility_service = FacilityServiceImpl(conn, self.activity_log_service)
        self.activity_type_service = ActivityTypeServiceImpl(
            conn, self.activity_log_service
        )
        self.emission_factor_service = EmissionFactorServiceImpl(
            conn, self.activity_log_service
        )
        self.activity_record_service = ActivityRecordServiceImpl(
            conn, self.activity_log_service
        )
        self.reduction_target_service = ReductionTargetServiceImpl(
            conn, self.activity_log_service
        )
        self.initiative_service = InitiativeServiceImpl(
            conn, self.activity_log_service
        )

    @staticmethod
    def _prompt_non_empty(prompt_text: str) -> str:
        value = input(prompt_text).strip()
        if not value:
            raise ValidationException("Input value cannot be empty.")
        return value

    @staticmethod
    def _prompt_int(prompt_text: str, allow_blank: bool = False):
        raw = input(prompt_text).strip()
        if allow_blank and raw == "":
            return None
        try:
            return int(raw)
        except ValueError as ex:
            raise ValidationException(
                f"Invalid integer '{raw}'. Please enter a whole number."
            ) from ex

    @staticmethod
    def _prompt_decimal(prompt_text: str) -> Decimal:
        raw = input(prompt_text).strip()
        if not raw:
            raise ValidationException("Numeric value cannot be empty.")
        try:
            value = Decimal(raw)
        except InvalidOperation as ex:
            raise ValidationException(
                f"Invalid decimal number '{raw}'."
            ) from ex
        if not value.is_finite():
            raise ValidationException("Value must be a finite number.")
        return value

    @staticmethod
    def _prompt_date(prompt_text: str, allow_blank: bool = False):
        raw = input(prompt_text).strip()
        if allow_blank and raw == "":
            return None
        try:
            return datetime.strptime(raw, "%Y-%m-%d").date()
        except ValueError as ex:
            raise ValidationException(
                f"Invalid date '{raw}'. Expected format YYYY-MM-DD."
            ) from ex

    @staticmethod
    def _run_action(action):
        """Execute a menu action and convert domain/DB exceptions into friendly messages."""
        try:
            action()
        except CarbonTrackerException as ex:
            print(f"\n[Rule / Domain Error] {ex}")
        except Exception as ex:
            print(f"\n[Unexpected Error] {ex}")

    def _switch_user(self):
        print("\n--- Select Actor Role ---")
        for key, role in self.ROLES.items():
            print(f"{key}. {role}")
        role_choice = self._prompt_non_empty("Select role (1-3): ")
        if role_choice not in self.ROLES:
            raise ValidationException("Invalid role selection. Choose 1, 2, or 3.")
        username = self._prompt_non_empty("Enter username (e.g., verifier_rohit): ")
        self.current_role = self.ROLES[role_choice]
        self.current_user = username
        print(f"Active user set to '{self.current_user}' ({self.current_role}).")

    # =========================================================================
    # FR1: Facilities & Activity Types
    # =========================================================================
    def _facility_and_type_menu(self):
        while True:
            print("\n========== FR1: FACILITIES & ACTIVITY TYPES ==========")
            print("1. Add Facility")
            print("2. View All Facilities")
            print("3. Update Facility")
            print("4. Delete Facility")
            print("5. Add Activity Type")
            print("6. View All Activity Types")
            print("7. Update Activity Type")
            print("8. Delete Activity Type")
            print("9. Back to Main Menu")

            choice = input("Enter choice: ").strip()
            if choice == "9":
                break
            elif choice == "1":
                self._run_action(self._add_facility)
            elif choice == "2":
                self._run_action(self._view_facilities)
            elif choice == "3":
                self._run_action(self._update_facility)
            elif choice == "4":
                self._run_action(self._delete_facility)
            elif choice == "5":
                self._run_action(self._add_activity_type)
            elif choice == "6":
                self._run_action(self._view_activity_types)
            elif choice == "7":
                self._run_action(self._update_activity_type)
            elif choice == "8":
                self._run_action(self._delete_activity_type)
            else:
                print("Invalid choice. Please enter 1-9.")

    def _add_facility(self):
        name = self._prompt_non_empty("Facility Name: ")
        location = self._prompt_non_empty("Location: ")
        ftype = self._prompt_non_empty("Facility Type (e.g., Office, Plant): ")
        created = self.facility_service.add_facility(
            Facility(facility_name=name, location=location, facility_type=ftype),
            performed_by=self.current_user,
        )
        print("Facility added:", created)

    def _view_facilities(self):
        facilities = self.facility_service.get_all_facilities()
        print("\n--- Facilities ---")
        if not facilities:
            print("No facilities found.")
        for item in facilities:
            print(item)

    def _update_facility(self):
        fid = self._prompt_int("Facility ID to update: ")
        existing = self.facility_service.get_facility_by_id(fid)
        print("Current:", existing)
        name = self._prompt_non_empty("New Facility Name: ")
        location = self._prompt_non_empty("New Location: ")
        ftype = self._prompt_non_empty("New Facility Type: ")
        updated = self.facility_service.update_facility(
            Facility(
                facility_id=fid,
                facility_name=name,
                location=location,
                facility_type=ftype,
            ),
            performed_by=self.current_user,
        )
        print("Facility updated:", updated)

    def _delete_facility(self):
        fid = self._prompt_int("Facility ID to delete: ")
        self.facility_service.delete_facility(fid, performed_by=self.current_user)
        print(f"Facility ID {fid} deleted successfully.")

    def _add_activity_type(self):
        name = self._prompt_non_empty("Activity Type Name: ")
        unit = self._prompt_non_empty("Unit (e.g., kWh, liters, therms, km): ")
        scope = self._prompt_non_empty("Scope (Scope 1 / Scope 2 / Scope 3): ")
        desc = input("Description (optional): ").strip()
        created = self.activity_type_service.add_activity_type(
            ActivityType(
                type_name=name, unit=unit, scope=scope, description=desc
            ),
            performed_by=self.current_user,
        )
        print("Activity Type added:", created)

    def _view_activity_types(self):
        items = self.activity_type_service.get_all_activity_types()
        print("\n--- Activity Types ---")
        if not items:
            print("No activity types found.")
        for item in items:
            print(item)

    def _update_activity_type(self):
        atid = self._prompt_int("ActivityType ID to update: ")
        existing = self.activity_type_service.get_activity_type_by_id(atid)
        print("Current:", existing)
        name = self._prompt_non_empty("New Type Name: ")
        unit = self._prompt_non_empty("New Unit: ")
        scope = self._prompt_non_empty("New Scope (Scope 1 / Scope 2 / Scope 3): ")
        desc = input("New Description (optional): ").strip()
        updated = self.activity_type_service.update_activity_type(
            ActivityType(
                activity_type_id=atid,
                type_name=name,
                unit=unit,
                scope=scope,
                description=desc,
            ),
            performed_by=self.current_user,
        )
        print("Activity Type updated:", updated)

    def _delete_activity_type(self):
        atid = self._prompt_int("ActivityType ID to delete: ")
        self.activity_type_service.delete_activity_type(
            atid, performed_by=self.current_user
        )
        print(f"ActivityType ID {atid} deleted successfully.")

    # =========================================================================
    # FR2: Emission Factors
    # =========================================================================
    def _emission_factor_menu(self):
        while True:
            print("\n========== FR2: EMISSION FACTORS BY YEAR ==========")
            print("1. Add Emission Factor")
            print("2. View All Emission Factors")
            print("3. Lookup Emission Factor by Activity Type & Year")
            print("4. Update Emission Factor")
            print("5. Back to Main Menu")

            choice = input("Enter choice: ").strip()
            if choice == "5":
                break
            elif choice == "1":
                self._run_action(self._add_emission_factor)
            elif choice == "2":
                self._run_action(self._view_emission_factors)
            elif choice == "3":
                self._run_action(self._lookup_emission_factor)
            elif choice == "4":
                self._run_action(self._update_emission_factor)
            else:
                print("Invalid choice. Please enter 1-5.")

    def _add_emission_factor(self):
        atid = self._prompt_int("ActivityType ID: ")
        year = self._prompt_int("Applicable Year (e.g., 2026): ")
        value = self._prompt_decimal("Factor Value (kg CO2e per unit): ")
        source = self._prompt_non_empty("Source (e.g., CEA / EPA / DEFRA): ")
        created = self.emission_factor_service.add_emission_factor(
            EmissionFactor(
                activity_type_id=atid,
                applicable_year=year,
                factor_value=value,
                source=source,
            ),
            performed_by=self.current_user,
        )
        print("Emission Factor added:", created)

    def _view_emission_factors(self):
        factors = self.emission_factor_service.get_all_emission_factors()
        print("\n--- Emission Factors ---")
        if not factors:
            print("No emission factors found.")
        for item in factors:
            print(item)

    def _lookup_emission_factor(self):
        atid = self._prompt_int("ActivityType ID: ")
        year = self._prompt_int("Year: ")
        factor = self.emission_factor_service.get_emission_factor_by_type_and_year(
            atid, year
        )
        print("Found Factor:", factor)

    def _update_emission_factor(self):
        fid = self._prompt_int("Factor ID to update: ")
        existing = self.emission_factor_service.get_emission_factor_by_id(fid)
        print("Current:", existing)
        value = self._prompt_decimal("New Factor Value: ")
        source = self._prompt_non_empty("New Source: ")
        updated = self.emission_factor_service.update_emission_factor(
            EmissionFactor(
                factor_id=fid,
                activity_type_id=existing.activity_type_id,
                applicable_year=existing.applicable_year,
                factor_value=value,
                source=source,
            ),
            performed_by=self.current_user,
        )
        print("Emission Factor updated:", updated)

    # =========================================================================
    # FR3 & FR5: Activity Data Logging, Submission & Verification
    # =========================================================================
    def _activity_and_verification_menu(self):
        while True:
            print("\n========== FR3 & FR5: ACTIVITY LOGGING & VERIFICATION ==========")
            print("1. Log Activity Data (Draft + Auto CO2e Calculation)")
            print("2. Submit Draft Activity Record (Draft -> Submitted)")
            print("3. Verify Submitted Activity Record (Submitted -> Verified)")
            print("4. View All Activity Records")
            print("5. View Activity Records by Status")
            print("6. Back to Main Menu")

            choice = input("Enter choice: ").strip()
            if choice == "6":
                break
            elif choice == "1":
                self._run_action(self._log_activity)
            elif choice == "2":
                self._run_action(self._submit_activity)
            elif choice == "3":
                self._run_action(self._verify_activity)
            elif choice == "4":
                self._run_action(lambda: self._view_activities(None))
            elif choice == "5":
                self._run_action(self._view_activities_by_status)
            else:
                print("Invalid choice. Please enter 1-6.")

    def _log_activity(self):
        fid = self._prompt_int("Facility ID: ")
        atid = self._prompt_int("ActivityType ID: ")
        act_date = self._prompt_date("Activity Date (YYYY-MM-DD): ")
        quantity = self._prompt_decimal("Quantity: ")
        notes = input("Notes (optional): ").strip()
        record = ActivityRecord(
            facility_id=fid,
            activity_type_id=atid,
            activity_date=act_date,
            quantity=quantity,
            entered_by=self.current_user,
            notes=notes,
        )
        created = self.activity_record_service.log_activity_data(record)
        print("Activity logged as Draft:")
        print(created)

    def _submit_activity(self):
        rid = self._prompt_int("Record ID to submit: ")
        updated = self.activity_record_service.submit_activity_record(
            rid, submitted_by=self.current_user
        )
        print("Activity submitted for verification:")
        print(updated)

    def _verify_activity(self):
        rid = self._prompt_int("Record ID to verify: ")
        updated = self.activity_record_service.verify_activity_record(
            rid, verifier=self.current_user
        )
        print("Activity verified successfully:")
        print(updated)

    def _view_activities(self, status_filter):
        records = self.activity_record_service.get_all_activity_records(
            status_filter=status_filter
        )
        print(
            f"\n--- Activity Records ({status_filter or 'All'}) ---"
        )
        if not records:
            print("No activity records found.")
        for rec in records:
            print(rec)

    def _view_activities_by_status(self):
        status = self._prompt_non_empty("Enter status (Draft / Submitted / Verified): ")
        self._view_activities(status)

    # =========================================================================
    # FR4 & Section 4.8: Reduction Targets & Initiatives
    # =========================================================================
    def _target_and_initiative_menu(self):
        while True:
            print("\n========== FR4: REDUCTION TARGETS & INITIATIVES ==========")
            print("1. Create Reduction Target")
            print("2. View All Reduction Targets")
            print("3. Create Initiative with Facilities (Transaction)")
            print("4. Assign Additional Facility to Initiative")
            print("5. View All Initiatives & Linked Facilities")
            print("6. Estimate Initiative Savings (4.8)")
            print("7. Back to Main Menu")

            choice = input("Enter choice: ").strip()
            if choice == "7":
                break
            elif choice == "1":
                self._run_action(self._add_target)
            elif choice == "2":
                self._run_action(self._view_targets)
            elif choice == "3":
                self._run_action(self._create_initiative)
            elif choice == "4":
                self._run_action(self._assign_facility)
            elif choice == "5":
                self._run_action(self._view_initiatives)
            elif choice == "6":
                self._run_action(self._estimate_initiative_saving)
            else:
                print("Invalid choice. Please enter 1-7.")

    def _add_target(self):
        fid = self._prompt_int("Facility ID: ")
        name = self._prompt_non_empty("Target Name: ")
        baseline_year = self._prompt_int("Baseline Year: ")
        target_year = self._prompt_int("Target Year: ")
        baseline_co2e = self._prompt_decimal("Baseline CO2e (kg): ")
        reduction_pct = self._prompt_decimal("Target Reduction % (e.g., 15): ")
        created = self.reduction_target_service.add_reduction_target(
            ReductionTarget(
                facility_id=fid,
                target_name=name,
                baseline_year=baseline_year,
                target_year=target_year,
                baseline_co2e=baseline_co2e,
                target_reduction_pct=reduction_pct,
                status="Active",
            ),
            performed_by=self.current_user,
        )
        print("Reduction Target created:", created)

    def _view_targets(self):
        targets = self.reduction_target_service.get_all_reduction_targets()
        print("\n--- Reduction Targets ---")
        if not targets:
            print("No reduction targets found.")
        for item in targets:
            print(item)

    def _create_initiative(self):
        target_id = self._prompt_int("Linked ReductionTarget ID (blank if none): ", allow_blank=True)
        name = self._prompt_non_empty("Initiative Name: ")
        desc = input("Description (optional): ").strip()
        start_date = self._prompt_date("Start Date (YYYY-MM-DD): ")
        end_date = self._prompt_date("End Date (YYYY-MM-DD, blank if open): ", allow_blank=True)
        est_saving = self._prompt_decimal("Estimated Annual Saving (kg CO2e): ")
        budget = self._prompt_decimal("Budget: ")

        count = self._prompt_int("How many facilities to assign?: ")
        if count <= 0:
            raise ValidationException("Facility count must be at least 1.")
        allocations = []
        for idx in range(count):
            print(f"  Assignment {idx + 1} of {count}:")
            fid = self._prompt_int("    Facility ID: ")
            alloc = self._prompt_decimal("    Allocated Annual Saving (kg CO2e): ")
            allocations.append((fid, alloc))

        created = self.initiative_service.create_initiative_with_facilities(
            Initiative(
                target_id=target_id,
                initiative_name=name,
                description=desc,
                start_date=start_date,
                end_date=end_date,
                estimated_annual_saving_co2e=est_saving,
                budget=budget,
                status="Active",
            ),
            allocations,
            performed_by=self.current_user,
        )
        print("Initiative and facility assignments committed:", created)

    def _assign_facility(self):
        iid = self._prompt_int("Initiative ID: ")
        fid = self._prompt_int("Facility ID: ")
        alloc = self._prompt_decimal("Allocated Annual Saving (kg CO2e): ")
        link = self.initiative_service.assign_facility_to_initiative(
            iid, fid, alloc, performed_by=self.current_user
        )
        print("Facility assigned:", link)

    def _view_initiatives(self):
        initiatives = self.initiative_service.get_all_initiatives()
        print("\n--- Initiatives ---")
        if not initiatives:
            print("No initiatives found.")
        for item in initiatives:
            print(item)
            linked = self.initiative_service.get_facilities_for_initiative(
                item.initiative_id
            )
            for fac in linked:
                print(
                    f"   -> Facility {fac['facility_id']} ({fac['facility_name']}): "
                    f"Allocated Saving = {fac['allocated_saving_co2e']} kg CO2e"
                )

    def _estimate_initiative_saving(self):
        iid = self._prompt_int("Initiative ID to estimate: ")
        summary = self.initiative_service.estimate_initiative_saving(iid)
        print("\n--- Initiative Saving Estimate ---")
        for key, value in summary.items():
            print(f"{key}: {value}")

    # =========================================================================
    # R1 - R3: Reports (Verified entries only)
    # =========================================================================
    def _reports_menu(self):
        while True:
            print("\n========== REPORTS (VERIFIED RECORDS ONLY) ==========")
            print("1. R1: Emissions per Facility per Quarter")
            print("2. R2: Progress Against Each Target")
            print("3. R3: Five Biggest Emission Sources")
            print("4. Back to Main Menu")

            choice = input("Enter choice: ").strip()
            if choice == "4":
                break
            elif choice == "1":
                self._run_action(self._show_r1)
            elif choice == "2":
                self._run_action(self._show_r2)
            elif choice == "3":
                self._run_action(self._show_r3)
            else:
                print("Invalid choice. Please enter 1-4.")

    def _show_r1(self):
        rows = self.activity_record_service.get_emissions_per_facility_per_quarter()
        print("\n--- R1: Emissions per Facility per Quarter (Verified Only) ---")
        if not rows:
            print("No verified records found.")
            return
        for row in rows:
            print(
                f"Facility: {row['facility_name']} (ID {row['facility_id']}) | "
                f"{row['year']} Q{row['quarter']} | "
                f"Records: {row['record_count']} | Total CO2e: {row['total_co2e']} kg"
            )

    def _show_r2(self):
        rows = self.activity_record_service.get_progress_against_targets()
        print("\n--- R2: Progress Against Each Target (Verified Only) ---")
        if not rows:
            print("No reduction targets found.")
            return
        for row in rows:
            print(
                f"[{row['target_id']}] {row['target_name']} ({row['facility_name']}) | "
                f"Baseline {row['baseline_year']}: {row['baseline_co2e']} -> "
                f"Target {row['target_year']}: {row['target_co2e']} | "
                f"Actual {row['target_year']}: {row['actual_target_year_co2e']} | "
                f"Progress: {row['progress_pct']}% ({row['status']})"
            )

    def _show_r3(self):
        rows = self.activity_record_service.get_top_five_emission_sources()
        print("\n--- R3: Top 5 Emission Sources (Verified Only) ---")
        if not rows:
            print("No verified emission sources found.")
            return
        for idx, row in enumerate(rows, start=1):
            print(
                f"{idx}. {row['facility_name']} - {row['activity_type_name']} ({row['scope']}) | "
                f"Qty: {row['total_quantity']} {row['unit']} | Total CO2e: {row['total_co2e']} kg"
            )

    # =========================================================================
    # Section 3.5: MongoDB Activity Log Menu
    # =========================================================================
    def _activity_log_menu(self):
        while True:
            print("\n========== MONGODB ACTIVITY LOG ==========")
            print("1. View Recent Activity Logs")
            print("2. Find Logs by Related Record ID")
            print("3. Find Logs by Date Range")
            print("4. View Operation Counts (Aggregation)")
            print("5. Back to Main Menu")

            choice = input("Enter choice: ").strip()
            if choice == "5":
                break
            elif choice == "1":
                self._run_action(self._view_recent_logs)
            elif choice == "2":
                self._run_action(self._find_logs_by_id)
            elif choice == "3":
                self._run_action(self._find_logs_by_dates)
            elif choice == "4":
                self._run_action(self._view_log_counts)
            else:
                print("Invalid choice. Please enter 1-5.")

    def _view_recent_logs(self):
        logs = self.activity_log_service.get_all_logs(limit=25)
        print("\n--- Recent Activity Logs ---")
        if not logs:
            print("No activity logs found.")
        for doc in logs:
            print(
                f"[{doc.get('timestamp')}] {doc.get('operation_name')} | "
                f"Record ID: {doc.get('related_record_id')} | "
                f"User: {doc.get('performed_by')} | Details: {doc.get('details')}"
            )

    def _find_logs_by_id(self):
        rid = self._prompt_int("Enter Related Record ID: ")
        logs = self.activity_log_service.find_logs_by_record_id(rid)
        print(f"\n--- Logs for Record ID {rid} ---")
        if not logs:
            print("No matching logs found.")
        for doc in logs:
            print(
                f"[{doc.get('timestamp')}] {doc.get('operation_name')} | "
                f"User: {doc.get('performed_by')} | Details: {doc.get('details')}"
            )

    def _find_logs_by_dates(self):
        start_d = self._prompt_date("Start Date (YYYY-MM-DD): ")
        end_d = self._prompt_date("End Date (YYYY-MM-DD): ")
        logs = self.activity_log_service.find_logs_by_date_range(start_d, end_d)
        print(f"\n--- Logs from {start_d} to {end_d} ---")
        if not logs:
            print("No matching logs found.")
        for doc in logs:
            print(
                f"[{doc.get('timestamp')}] {doc.get('operation_name')} | "
                f"Record ID: {doc.get('related_record_id')} | "
                f"User: {doc.get('performed_by')} | Details: {doc.get('details')}"
            )

    def _view_log_counts(self):
        counts = self.activity_log_service.count_operations_by_type()
        print("\n--- Operation Counts (MongoDB Aggregation) ---")
        if not counts:
            print("No activity logs found.")
        for row in counts:
            print(f"{row['operation_name']}: {row['count']}")

    def run(self):
        """Run the interactive menu loop."""
        print("==========================================================")
        print("   CARBON FOOTPRINT AND ESG REPORTING TRACKER (CONSOLE)   ")
        print("==========================================================")

        try:
            self._init_services()
        except DatabaseConnectionException as ex:
            print(f"\n[Database Connection Error] {ex}")
            print("Verify SQL Server is running and db.properties is configured.")
            return

        try:
            while True:
                print(
                    f"\nActive User: {self.current_user} ({self.current_role})"
                )
                print("========== MAIN MENU ==========")
                print("1. Switch User / Actor Role")
                print("2. Facility & Activity Type Management (FR1)")
                print("3. Emission Factor Management (FR2)")
                print("4. Activity Data & Verification Workflow (FR3, FR5)")
                print("5. Reduction Targets & Initiatives (FR4, Optional 4.8)")
                print("6. Reports R1 - R3 (Verified Records Only)")
                print("7. MongoDB Activity Log & Operation Counts")
                print("8. Exit")

                choice = input("Enter your choice (1-8): ").strip()
                if choice == "1":
                    self._run_action(self._switch_user)
                elif choice == "2":
                    self._facility_and_type_menu()
                elif choice == "3":
                    self._emission_factor_menu()
                elif choice == "4":
                    self._activity_and_verification_menu()
                elif choice == "5":
                    self._target_and_initiative_menu()
                elif choice == "6":
                    self._reports_menu()
                elif choice == "7":
                    self._activity_log_menu()
                elif choice == "8":
                    print("\nThank you for using Carbon Footprint and ESG Reporting Tracker!")
                    break
                else:
                    print("Invalid choice. Please enter a number from 1 to 8.")
        finally:
            DBConnUtil.close_connection()
            MongoConnUtil.close_connection()

    @staticmethod
    def main():
        app = MainModule()
        app.run()


if __name__ == "__main__":
    MainModule.main()
