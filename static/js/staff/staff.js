(function () {
    const staffPage = document.querySelector('.staff-page[data-staff-page]');
    if (!staffPage) return;

    const staffMembers = Array.isArray(window.STAFF_MEMBERS) ? window.STAFF_MEMBERS : [];
    const scheduleShifts = Array.isArray(window.STAFF_SCHEDULE) ? window.STAFF_SCHEDULE : [];
    const availabilityRecords = Array.isArray(window.STAFF_AVAILABILITY) ? window.STAFF_AVAILABILITY : [];
    const timeOffRequests = Array.isArray(window.STAFF_TIME_OFF) ? window.STAFF_TIME_OFF : [];
    const timecardRecords = Array.isArray(window.STAFF_TIMECARDS)
        ? window.STAFF_TIMECARDS.map(record => ({ ...record })) : [];
    const activityRecords = Array.isArray(window.STAFF_ACTIVITY) ? window.STAFF_ACTIVITY : [];
    const workdayEvents = [];
    let activeWorkday = null;
    let workdayClockInterval = null;

    function escapeHTML(value) {
        return String(value ?? '').replace(/[&<>"']/g, character => ({
            '&': '&amp;',
            '<': '&lt;',
            '>': '&gt;',
            '"': '&quot;',
            "'": '&#39;'
        })[character]);
    }

    function statusClass(status) {
        return String(status || '').toLowerCase().replace(/[^a-z]+/g, '-');
    }

    function setTeamSummary() {
        const count = document.getElementById('staffMemberCount');
        const active = document.getElementById('staffActiveCount');
        const invited = document.getElementById('staffInvitedCount');
        const roles = document.getElementById('staffRoleCount');

        if (count) count.textContent = String(staffMembers.length);
        if (active) active.textContent = String(staffMembers.filter(member => member.status === 'Active').length);
        if (invited) invited.textContent = String(staffMembers.filter(member => member.status === 'Invited').length);
        if (roles) roles.textContent = String(new Set(staffMembers.map(member => member.role)).size);
    }

    function renderMembers() {
        const body = document.getElementById('staffMembersTableBody');
        if (!body) return;

        const search = document.getElementById('staffMemberSearch');
        const role = document.getElementById('staffRoleFilter');
        const status = document.getElementById('staffStatusFilter');
        const query = (search?.value || '').trim().toLocaleLowerCase();
        const selectedRole = role?.value || '';
        const selectedStatus = status?.value || '';
        const rows = staffMembers.filter(member => {
            const searchable = [member.name, member.email, member.id, member.role, member.store_name]
                .join(' ').toLocaleLowerCase();
            return searchable.includes(query) &&
                (!selectedRole || member.role === selectedRole) &&
                (!selectedStatus || member.status === selectedStatus);
        });

        body.innerHTML = rows.map(member => {
            const safeStatus = escapeHTML(member.status);
            const safeClass = escapeHTML(statusClass(member.status));
            return '<tr>' +
                '<td><span class="staff-primary-value">' + escapeHTML(member.name) +
                '</span><span class="staff-secondary-value">' + escapeHTML(member.email) + '</span></td>' +
                '<td>' + escapeHTML(member.role) + '</td>' +
                '<td>' + escapeHTML(member.store_name || 'Not assigned') + '</td>' +
                '<td><span class="staff-status is-' + safeClass + '">' + safeStatus + '</span></td>' +
                '<td><span class="staff-member-id">' + escapeHTML(member.id) + '</span></td>' +
                '</tr>';
        }).join('');

        const count = document.getElementById('staffMemberResultCount');
        const emptyState = document.getElementById('staffMembersEmptyState');
        const table = document.getElementById('staffMembersTable');
        if (count) count.textContent = rows.length + (rows.length === 1 ? ' member' : ' members');
        if (emptyState) emptyState.hidden = rows.length > 0;
        if (table) table.hidden = rows.length === 0;
    }

    function renderAssignments() {
        const body = document.getElementById('storeAssignmentsTableBody');
        if (!body) return;

        const count = document.getElementById('assignmentMemberCount');
        const assignedCount = document.getElementById('assignedMemberCount');
        const unassignedCount = document.getElementById('unassignedMemberCount');
        const assignedMembers = staffMembers.filter(member => Boolean(member.store_name));
        const unassignedMembers = staffMembers.length - assignedMembers.length;
        if (count) count.textContent = String(staffMembers.length);
        if (assignedCount) assignedCount.textContent = String(assignedMembers.length);
        if (unassignedCount) unassignedCount.textContent = String(unassignedMembers);

        const search = document.getElementById('assignmentSearch');
        const assignmentFilter = document.getElementById('assignmentStatusFilter');
        const query = (search?.value || '').trim().toLocaleLowerCase();
        const selectedAssignment = assignmentFilter?.value || '';
        const rows = staffMembers.filter(member => {
            const isAssigned = Boolean(member.store_name);
            const searchable = [member.name, member.email, member.id, member.role, member.store_name]
                .join(' ').toLocaleLowerCase();
            return searchable.includes(query) &&
                (!selectedAssignment || (selectedAssignment === 'assigned' ? isAssigned : !isAssigned));
        });

        body.innerHTML = rows.map(member => {
            const isAssigned = Boolean(member.store_name);
            return '<tr>' +
                '<td><span class="staff-primary-value">' + escapeHTML(member.name) +
                '</span><span class="staff-secondary-value">' + escapeHTML(member.id) + '</span></td>' +
                '<td>' + escapeHTML(member.role) + '</td>' +
                '<td>' + escapeHTML(member.store_name || 'Not assigned') + '</td>' +
                '<td><span class="staff-assignment-status ' + (isAssigned ? 'is-assigned' : 'is-unassigned') + '">' +
                (isAssigned ? 'Assigned' : 'Unassigned') + '</span></td>' +
                '<td><span class="staff-status is-' + escapeHTML(statusClass(member.status)) + '">' +
                escapeHTML(member.status) + '</span></td>' +
                '</tr>';
        }).join('');

        const resultCount = document.getElementById('assignmentResultCount');
        const emptyState = document.getElementById('storeAssignmentsEmptyState');
        const table = document.getElementById('storeAssignmentsTable');
        if (resultCount) resultCount.textContent = rows.length + (rows.length === 1 ? ' member' : ' members');
        if (emptyState) emptyState.hidden = rows.length > 0;
        if (table) table.hidden = rows.length === 0;
    }

    function clearFilters(ids, render) {
        ids.forEach(id => {
            const control = document.getElementById(id);
            if (control) control.value = '';
        });
        render();
        document.getElementById(ids[0])?.focus();
    }

    function memberById(memberId) {
        return staffMembers.find(member => member.id === memberId);
    }

    function formatShortDate(date) {
        return new Intl.DateTimeFormat('en', { month: 'short', day: 'numeric' }).format(date);
    }

    function formatLongDate(value) {
        const date = new Date(value + 'T00:00:00');
        return new Intl.DateTimeFormat('en', {
            month: 'short', day: 'numeric', year: 'numeric'
        }).format(date);
    }

    function startOfWeek(date) {
        const monday = new Date(date.getFullYear(), date.getMonth(), date.getDate());
        const weekday = (monday.getDay() + 6) % 7;
        monday.setDate(monday.getDate() - weekday);
        return monday;
    }

    function renderSchedule() {
        const tableHead = document.getElementById('scheduleTableHead');
        const tableBody = document.getElementById('scheduleTableBody');
        if (!tableHead || !tableBody) return;

        let weekStart = startOfWeek(new Date());
        const weekRange = document.getElementById('scheduleWeekRange');
        const memberFilter = document.getElementById('scheduleMemberFilter');
        const emptyState = document.getElementById('scheduleEmptyState');
        const table = document.getElementById('scheduleTable');

        function drawWeek() {
            const days = Array.from({ length: 7 }, (_, index) => {
                const date = new Date(weekStart);
                date.setDate(weekStart.getDate() + index);
                return date;
            });
            if (weekRange) {
                weekRange.textContent = formatShortDate(days[0]) + ' – ' + formatShortDate(days[6]) +
                    (days[0].getFullYear() === days[6].getFullYear() ? ', ' + days[6].getFullYear() : '');
            }

            tableHead.innerHTML = '<tr><th scope="col">Team member</th>' + days.map((date, index) =>
                '<th scope="col"><span class="schedule-day-heading">' +
                ['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun'][index] +
                '</span><span class="schedule-date-heading">' + date.getDate() + '</span></th>'
            ).join('') + '</tr>';

            const selectedMember = memberFilter?.value || '';
            const members = staffMembers.filter(member => !selectedMember || member.id === selectedMember);
            tableBody.innerHTML = members.map(member => {
                const shifts = scheduleShifts.filter(shift => shift.member_id === member.id);
                const cells = days.map((date, weekday) => {
                    const shift = shifts.find(entry => Number(entry.weekday) === weekday);
                    if (!shift) return '<td><span class="schedule-day-empty" aria-label="No demo shift">—</span></td>';
                    return '<td><div class="schedule-shift-card"><strong>' +
                        escapeHTML(shift.start_time) + '–' + escapeHTML(shift.end_time) +
                        '</strong><span>Store shift</span></div></td>';
                }).join('');
                return '<tr><td><span class="staff-primary-value">' + escapeHTML(member.name) +
                    '</span><span class="staff-secondary-value">' + escapeHTML(member.role) +
                    '</span></td>' + cells + '</tr>';
            }).join('');

            const hasRows = members.length > 0;
            if (emptyState) emptyState.hidden = hasRows;
            if (table) table.hidden = !hasRows;
        }

        const previous = document.getElementById('previousScheduleWeek');
        const next = document.getElementById('nextScheduleWeek');
        const current = document.getElementById('currentScheduleWeek');
        previous?.addEventListener('click', () => {
            weekStart.setDate(weekStart.getDate() - 7);
            drawWeek();
        });
        next?.addEventListener('click', () => {
            weekStart.setDate(weekStart.getDate() + 7);
            drawWeek();
        });
        current?.addEventListener('click', () => {
            weekStart = startOfWeek(new Date());
            drawWeek();
        });
        memberFilter?.addEventListener('change', drawWeek);

        const shiftCount = document.getElementById('scheduleShiftCount');
        const memberCount = document.getElementById('scheduleMemberCount');
        if (shiftCount) shiftCount.textContent = String(scheduleShifts.length);
        if (memberCount) memberCount.textContent = String(new Set(scheduleShifts.map(shift => shift.member_id)).size);
        drawWeek();
    }

    function renderAvailability() {
        const body = document.getElementById('availabilityTableBody');
        if (!body) return;

        const search = document.getElementById('availabilitySearch');
        const statusFilter = document.getElementById('availabilityStatusFilter');
        const query = (search?.value || '').trim().toLocaleLowerCase();
        const selectedStatus = statusFilter?.value || '';
        const records = availabilityRecords.map(record => ({
            record,
            member: memberById(record.member_id)
        })).filter(entry => entry.member);
        const filtered = records.filter(({ record, member }) => {
            const hasAvailability = record.days.some(day => day.status !== 'not-set');
            const searchable = [member.name, member.email, member.id, member.role].join(' ').toLocaleLowerCase();
            return searchable.includes(query) && (!selectedStatus ||
                (selectedStatus === 'recorded' ? hasAvailability : !hasAvailability));
        });

        const daysMarkup = day => {
            if (day.status === 'available') {
                return '<span class="availability-cell is-available"><strong>Available</strong><span>' +
                    escapeHTML(day.start_time || '') + '–' + escapeHTML(day.end_time || '') + '</span></span>';
            }
            if (day.status === 'unavailable') {
                return '<span class="availability-cell is-unavailable"><strong>Unavailable</strong></span>';
            }
            return '<span class="availability-cell is-not-set"><strong>Not set</strong></span>';
        };

        body.innerHTML = filtered.map(({ record, member }) =>
            '<tr><td><span class="staff-primary-value">' + escapeHTML(member.name) +
            '</span><span class="staff-secondary-value">' + escapeHTML(member.role) +
            '</span></td>' + record.days.map(day => '<td>' + daysMarkup(day) + '</td>').join('') + '</tr>'
        ).join('');

        const count = document.getElementById('availabilityResultCount');
        const emptyState = document.getElementById('availabilityEmptyState');
        const table = document.getElementById('availabilityTable');
        if (count) count.textContent = filtered.length + (filtered.length === 1 ? ' member' : ' members');
        if (emptyState) emptyState.hidden = filtered.length > 0;
        if (table) table.hidden = filtered.length === 0;
    }

    function setAvailabilitySummary() {
        const recorded = availabilityRecords.filter(record =>
            record.days.some(day => day.status !== 'not-set')
        ).length;
        const teamCount = document.getElementById('availabilityTeamCount');
        const recordedCount = document.getElementById('availabilityRecordedCount');
        const unsetCount = document.getElementById('availabilityUnsetCount');
        if (teamCount) teamCount.textContent = String(staffMembers.length);
        if (recordedCount) recordedCount.textContent = String(recorded);
        if (unsetCount) unsetCount.textContent = String(Math.max(0, staffMembers.length - recorded));
    }

    function renderTimeOff() {
        const body = document.getElementById('timeOffTableBody');
        if (!body) return;

        const search = document.getElementById('timeOffSearch');
        const statusFilter = document.getElementById('timeOffStatusFilter');
        const query = (search?.value || '').trim().toLocaleLowerCase();
        const selectedStatus = statusFilter?.value || '';
        const requests = timeOffRequests.map(request => ({
            request,
            member: memberById(request.member_id)
        })).filter(entry => entry.member);
        const filtered = requests.filter(({ request, member }) => {
            const searchable = [request.id, request.type, member.name, member.role].join(' ').toLocaleLowerCase();
            return searchable.includes(query) && (!selectedStatus || request.status === selectedStatus);
        });

        body.innerHTML = filtered.map(({ request, member }) =>
            '<tr><td><span class="staff-primary-value">' + escapeHTML(member.name) +
            '</span><span class="staff-secondary-value">' + escapeHTML(member.role) + '</span></td>' +
            '<td>' + escapeHTML(request.type) + '</td>' +
            '<td><span class="staff-primary-value">' + formatLongDate(request.start_date) +
            ' – ' + formatLongDate(request.end_date) + '</span></td>' +
            '<td>' + formatLongDate(request.submitted_date) + '</td>' +
            '<td><span class="time-off-status is-' + escapeHTML(statusClass(request.status)) + '">' +
            escapeHTML(request.status) + '</span></td>' +
            '<td><span class="staff-member-id">' + escapeHTML(request.id) + '</span></td></tr>'
        ).join('');

        const resultCount = document.getElementById('timeOffResultCount');
        const emptyState = document.getElementById('timeOffEmptyState');
        const table = document.getElementById('timeOffTable');
        if (resultCount) resultCount.textContent = filtered.length + (filtered.length === 1 ? ' request' : ' requests');
        if (emptyState) emptyState.hidden = filtered.length > 0;
        if (table) table.hidden = filtered.length === 0;
    }

    function setTimeOffSummary() {
        const total = document.getElementById('timeOffRequestCount');
        const pending = document.getElementById('timeOffPendingCount');
        const approved = document.getElementById('timeOffApprovedCount');
        if (total) total.textContent = String(timeOffRequests.length);
        if (pending) pending.textContent = String(timeOffRequests.filter(request => request.status === 'Pending').length);
        if (approved) approved.textContent = String(timeOffRequests.filter(request => request.status === 'Approved').length);
    }

    function formatTime(date) {
        return new Intl.DateTimeFormat('en', {
            hour: '2-digit', minute: '2-digit', second: '2-digit', hour12: false
        }).format(date);
    }

    function formatClockTime(date) {
        return new Intl.DateTimeFormat('en', {
            hour: '2-digit', minute: '2-digit', hour12: false
        }).format(date);
    }

    function formatElapsed(milliseconds) {
        const totalSeconds = Math.max(0, Math.floor(milliseconds / 1000));
        const hours = Math.floor(totalSeconds / 3600);
        const minutes = Math.floor((totalSeconds % 3600) / 60);
        const seconds = totalSeconds % 60;
        return [hours, minutes, seconds].map(value => String(value).padStart(2, '0')).join(':');
    }

    function localDateValue(date) {
        return [date.getFullYear(), String(date.getMonth() + 1).padStart(2, '0'),
            String(date.getDate()).padStart(2, '0')].join('-');
    }

    function createWorkdayEvent(memberId, event, time, reference) {
        workdayEvents.unshift({
            id: 'SESSION-' + Date.now(),
            member_id: memberId,
            event,
            time,
            reference
        });
    }

    function renderWorkdayEvents() {
        const list = document.getElementById('workdayEventList');
        if (!list) return;
        const emptyState = document.getElementById('workdayEventEmpty');
        const eventCount = document.getElementById('workdayEventCount');
        if (eventCount) eventCount.textContent = workdayEvents.length + (workdayEvents.length === 1 ? ' event' : ' events');
        if (emptyState) emptyState.hidden = workdayEvents.length > 0;

        list.querySelectorAll('.workday-event-row').forEach(row => row.remove());
        workdayEvents.forEach(entry => {
            const member = memberById(entry.member_id);
            const row = document.createElement('article');
            row.className = 'workday-event-row';
            const time = document.createElement('time');
            time.dateTime = entry.time.toISOString();
            time.textContent = formatTime(entry.time);
            const description = document.createElement('div');
            description.className = 'workday-event-copy';
            const heading = document.createElement('strong');
            heading.textContent = entry.event;
            const detail = document.createElement('span');
            detail.textContent = (member?.name || 'Demo team member') + ' · ' + entry.reference;
            description.append(heading, detail);
            row.append(time, description);
            list.append(row);
        });
    }

    function renderWorkdayState() {
        const clock = document.getElementById('workdayCurrentTime');
        const currentDate = document.getElementById('workdayCurrentDate');
        const memberSelect = document.getElementById('workdayMemberSelect');
        const actionButton = document.getElementById('workdayClockAction');
        const stateMessage = document.getElementById('workdayStateMessage');
        const elapsedRow = document.getElementById('workdayElapsedRow');
        const elapsedTime = document.getElementById('workdayElapsedTime');
        const indicator = document.getElementById('workdayLiveIndicator');
        const summary = document.getElementById('workdayStatusSummary');
        if (!clock || !memberSelect || !actionButton) return;

        const now = new Date();
        clock.textContent = formatTime(now);
        if (currentDate) {
            currentDate.textContent = new Intl.DateTimeFormat('en', {
                weekday: 'long', month: 'long', day: 'numeric', year: 'numeric'
            }).format(now);
        }

        const selectedMember = memberById(memberSelect.value);
        const isActive = Boolean(activeWorkday);
        memberSelect.disabled = isActive;
        actionButton.disabled = !isActive && !selectedMember;
        actionButton.textContent = isActive ? 'End demo workday' : 'Start demo workday';
        actionButton.classList.toggle('is-ending', isActive);
        if (stateMessage) {
            stateMessage.textContent = isActive
                ? (memberById(activeWorkday.memberId)?.name || 'Team member') + ' is clocked in for this demo session.'
                : (selectedMember ? 'Ready to start a demo workday for ' + selectedMember.name + '.'
                    : 'Choose a demo team member to begin.');
        }
        if (indicator) {
            indicator.classList.toggle('is-active', isActive);
            indicator.innerHTML = '<i aria-hidden="true"></i> ' + (isActive ? 'Workday active' : 'Not active');
        }
        if (summary) summary.textContent = isActive ? 'In progress' : 'Not started';
        if (elapsedRow) elapsedRow.hidden = !isActive;
        if (isActive && elapsedTime) elapsedTime.textContent = formatElapsed(now - activeWorkday.startedAt);

        const recordCount = document.getElementById('workdayRecordCount');
        if (recordCount) recordCount.textContent = String(timecardRecords.length);
    }

    function renderWorkday() {
        const actionButton = document.getElementById('workdayClockAction');
        const memberSelect = document.getElementById('workdayMemberSelect');
        if (!actionButton || !memberSelect) return;

        memberSelect.addEventListener('change', renderWorkdayState);
        actionButton.addEventListener('click', () => {
            const now = new Date();
            if (!activeWorkday) {
                const member = memberById(memberSelect.value);
                if (!member) return;
                activeWorkday = { memberId: member.id, startedAt: now };
                createWorkdayEvent(member.id, 'Demo workday started', now, 'Workday');
                workdayClockInterval = window.setInterval(renderWorkdayState, 1000);
            } else {
                const session = activeWorkday;
                const member = memberById(session.memberId);
                const elapsedMinutes = Math.floor((now - session.startedAt) / 60000);
                const duration = Math.floor(elapsedMinutes / 60) + 'h ' +
                    String(elapsedMinutes % 60).padStart(2, '0') + 'm';
                const timecard = {
                    id: 'TC-DEMO-' + Date.now(),
                    member_id: session.memberId,
                    date: localDateValue(session.startedAt),
                    clock_in: formatClockTime(session.startedAt),
                    clock_out: formatClockTime(now),
                    recorded_duration: duration,
                    status: 'Closed'
                };
                timecardRecords.unshift(timecard);
                createWorkdayEvent(session.memberId, 'Demo workday ended', now, timecard.id);
                activeWorkday = null;
                window.clearInterval(workdayClockInterval);
                workdayClockInterval = null;
                memberSelect.disabled = false;
            }
            renderWorkdayState();
            renderWorkdayEvents();
        });

        renderWorkdayState();
        renderWorkdayEvents();
    }

    function renderTimecards() {
        const body = document.getElementById('timecardsTableBody');
        if (!body) return;
        const search = document.getElementById('timecardSearch');
        const statusFilter = document.getElementById('timecardStatusFilter');
        const query = (search?.value || '').trim().toLocaleLowerCase();
        const selectedStatus = statusFilter?.value || '';
        const filtered = timecardRecords.map(record => ({ record, member: memberById(record.member_id) }))
            .filter(entry => entry.member)
            .filter(({ record, member }) => {
                const searchable = [record.id, record.date, member.name, member.role].join(' ').toLocaleLowerCase();
                return searchable.includes(query) && (!selectedStatus || record.status === selectedStatus);
            });

        body.innerHTML = filtered.map(({ record, member }) =>
            '<tr><td><span class="staff-primary-value">' + escapeHTML(member.name) +
            '</span><span class="staff-secondary-value">' + escapeHTML(member.role) + '</span></td>' +
            '<td>' + formatLongDate(record.date) + '</td>' +
            '<td>' + escapeHTML(record.clock_in || '—') + '</td>' +
            '<td>' + escapeHTML(record.clock_out || '—') + '</td>' +
            '<td>' + escapeHTML(record.recorded_duration || 'In progress') + '</td>' +
            '<td><span class="timecard-status is-' + escapeHTML(statusClass(record.status)) + '">' +
            escapeHTML(record.status) + '</span></td>' +
            '<td><span class="staff-member-id">' + escapeHTML(record.id) + '</span></td></tr>'
        ).join('');

        const total = document.getElementById('timecardTotalCount');
        const open = document.getElementById('timecardOpenCount');
        const closed = document.getElementById('timecardClosedCount');
        const resultCount = document.getElementById('timecardResultCount');
        const emptyState = document.getElementById('timecardsEmptyState');
        const table = document.getElementById('timecardsTable');
        if (total) total.textContent = String(timecardRecords.length);
        if (open) open.textContent = String(timecardRecords.filter(record => record.status === 'Open').length);
        if (closed) closed.textContent = String(timecardRecords.filter(record => record.status === 'Closed').length);
        if (resultCount) resultCount.textContent = filtered.length + (filtered.length === 1 ? ' record' : ' records');
        if (emptyState) emptyState.hidden = filtered.length > 0;
        if (table) table.hidden = filtered.length === 0;
    }

    function renderStaffActivity() {
        const body = document.getElementById('staffActivityTableBody');
        if (!body) return;
        const search = document.getElementById('staffActivitySearch');
        const areaFilter = document.getElementById('staffActivityAreaFilter');
        const query = (search?.value || '').trim().toLocaleLowerCase();
        const selectedArea = areaFilter?.value || '';
        const events = activityRecords.map(event => ({ event, member: memberById(event.member_id) }))
            .filter(entry => entry.member)
            .sort((left, right) => new Date(right.event.occurred_at) - new Date(left.event.occurred_at));
        const filtered = events.filter(({ event, member }) => {
            const searchable = [member.name, member.role, event.event, event.reference, event.area]
                .join(' ').toLocaleLowerCase();
            return searchable.includes(query) && (!selectedArea || event.area === selectedArea);
        });

        body.innerHTML = filtered.map(({ event, member }) => {
            const occurredAt = new Date(event.occurred_at);
            return '<tr><td><span class="staff-primary-value">' + formatLongDate(localDateValue(occurredAt)) +
                '</span><span class="staff-secondary-value">' + formatClockTime(occurredAt) + '</span></td>' +
                '<td><span class="staff-primary-value">' + escapeHTML(member.name) +
                '</span><span class="staff-secondary-value">' + escapeHTML(member.role) + '</span></td>' +
                '<td>' + escapeHTML(event.event) + '</td>' +
                '<td><span class="staff-area-tag">' + escapeHTML(event.area) + '</span></td>' +
                '<td><span class="staff-member-id">' + escapeHTML(event.reference) + '</span></td></tr>';
        }).join('');

        const total = document.getElementById('staffActivityCount');
        const tracking = document.getElementById('staffTimeTrackingActivityCount');
        const scheduling = document.getElementById('staffSchedulingActivityCount');
        const resultCount = document.getElementById('staffActivityResultCount');
        const emptyState = document.getElementById('staffActivityEmptyState');
        const table = document.getElementById('staffActivityTable');
        if (total) total.textContent = String(activityRecords.length);
        if (tracking) tracking.textContent = String(activityRecords.filter(event =>
            ['Workday', 'Timecards'].includes(event.area)).length);
        if (scheduling) scheduling.textContent = String(activityRecords.filter(event => event.area === 'Scheduling').length);
        if (resultCount) resultCount.textContent = filtered.length + (filtered.length === 1 ? ' event' : ' events');
        if (emptyState) emptyState.hidden = filtered.length > 0;
        if (table) table.hidden = filtered.length === 0;
    }

    setTeamSummary();
    renderMembers();
    renderAssignments();
    renderSchedule();
    setAvailabilitySummary();
    renderAvailability();
    setTimeOffSummary();
    renderTimeOff();
    renderWorkday();
    renderTimecards();
    renderStaffActivity();

    ['staffMemberSearch', 'staffRoleFilter', 'staffStatusFilter'].forEach(id => {
        document.getElementById(id)?.addEventListener('input', renderMembers);
        document.getElementById(id)?.addEventListener('change', renderMembers);
    });
    ['assignmentSearch', 'assignmentStatusFilter'].forEach(id => {
        document.getElementById(id)?.addEventListener('input', renderAssignments);
        document.getElementById(id)?.addEventListener('change', renderAssignments);
    });

    document.getElementById('clearStaffFilters')?.addEventListener('click', () =>
        clearFilters(['staffMemberSearch', 'staffRoleFilter', 'staffStatusFilter'], renderMembers)
    );
    document.getElementById('clearAssignmentFilters')?.addEventListener('click', () =>
        clearFilters(['assignmentSearch', 'assignmentStatusFilter'], renderAssignments)
    );
    ['availabilitySearch', 'availabilityStatusFilter'].forEach(id => {
        document.getElementById(id)?.addEventListener('input', renderAvailability);
        document.getElementById(id)?.addEventListener('change', renderAvailability);
    });
    ['timeOffSearch', 'timeOffStatusFilter'].forEach(id => {
        document.getElementById(id)?.addEventListener('input', renderTimeOff);
        document.getElementById(id)?.addEventListener('change', renderTimeOff);
    });
    document.getElementById('clearAvailabilityFilters')?.addEventListener('click', () =>
        clearFilters(['availabilitySearch', 'availabilityStatusFilter'], renderAvailability)
    );
    document.getElementById('clearTimeOffFilters')?.addEventListener('click', () =>
        clearFilters(['timeOffSearch', 'timeOffStatusFilter'], renderTimeOff)
    );
    ['timecardSearch', 'timecardStatusFilter'].forEach(id => {
        document.getElementById(id)?.addEventListener('input', renderTimecards);
        document.getElementById(id)?.addEventListener('change', renderTimecards);
    });
    ['staffActivitySearch', 'staffActivityAreaFilter'].forEach(id => {
        document.getElementById(id)?.addEventListener('input', renderStaffActivity);
        document.getElementById(id)?.addEventListener('change', renderStaffActivity);
    });
    document.getElementById('clearTimecardFilters')?.addEventListener('click', () =>
        clearFilters(['timecardSearch', 'timecardStatusFilter'], renderTimecards)
    );
    document.getElementById('clearStaffActivityFilters')?.addEventListener('click', () =>
        clearFilters(['staffActivitySearch', 'staffActivityAreaFilter'], renderStaffActivity)
    );
}());
