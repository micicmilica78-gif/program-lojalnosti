(function () {
    const staffPage = document.querySelector('.staff-page[data-staff-page]');
    if (!staffPage) return;

    const staffMembers = Array.isArray(window.STAFF_MEMBERS) ? window.STAFF_MEMBERS : [];
    const activityRecords = Array.isArray(window.STAFF_ACTIVITY) ? window.STAFF_ACTIVITY : [];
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

    function formatClockTime(date) {
        return new Intl.DateTimeFormat('en', {
            hour: '2-digit', minute: '2-digit', hour12: false
        }).format(date);
    }

    function localDateValue(date) {
        return [date.getFullYear(), String(date.getMonth() + 1).padStart(2, '0'),
            String(date.getDate()).padStart(2, '0')].join('-');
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
            event.area === 'Cashier').length);
        if (scheduling) scheduling.textContent = String(activityRecords.filter(event => event.area === 'Customer Support').length);
        if (resultCount) resultCount.textContent = filtered.length + (filtered.length === 1 ? ' event' : ' events');
        if (emptyState) emptyState.hidden = filtered.length > 0;
        if (table) table.hidden = filtered.length === 0;
    }

    setTeamSummary();
    renderMembers();
    renderAssignments();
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
    ['staffActivitySearch', 'staffActivityAreaFilter'].forEach(id => {
        document.getElementById(id)?.addEventListener('input', renderStaffActivity);
        document.getElementById(id)?.addEventListener('change', renderStaffActivity);
    });
    document.getElementById('clearStaffActivityFilters')?.addEventListener('click', () =>
        clearFilters(['staffActivitySearch', 'staffActivityAreaFilter'], renderStaffActivity)
    );
}());
