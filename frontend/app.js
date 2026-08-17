const API_BASE = "https://salesforce-crud-app-6da3.onrender.com";

const OBJECTS = [
    "Account",
    "Opportunity",
    "Lead",
    "Contact",
    "Case"
];

let selectedObject = "Account";
let fields = [];
let records = [];

let offset = 0;
const PAGE_SIZE = 20;
let loading = false;
let hasMore = true;

let editingRecord = null;


// ===============================
// INITIALIZATION
// ===============================

document.addEventListener("DOMContentLoaded", () => {
    console.log("Salesforce CRUD App started");

    setupObjectDropdown();
    setupButtons();
    setupInfiniteScroll();

    checkAuth();
});


// ===============================
// AUTHENTICATION
// ===============================

async function checkAuth() {

    try {

        const response = await fetch(`${API_BASE}/auth/status`);

        const data = await response.json();

        console.log("Auth status:", data);

        if (data.has_access_token && data.has_instance_url) {

            showDashboard();

            await loadObject();

        } else {

            showLogin();

        }

    } catch (error) {

        console.error("Authentication check failed:", error);

        showLogin();

    }
}


function login() {

    console.log("Login button clicked");

    window.location.href = `${API_BASE}/auth/login`;

}


async function logout() {

    try {

        await fetch(`${API_BASE}/auth/logout`);

    } catch (error) {

        console.error("Logout error:", error);

    }

    // Remove any frontend state
    records = [];
    fields = [];
    offset = 0;
    hasMore = true;

    // Go back to login page
    window.location.href = "index.html";

}


function showLogin() {

    const loginPage = document.getElementById("loginPage");
    const dashboard = document.getElementById("dashboard");

    if (loginPage) {
        loginPage.classList.remove("hidden");
    }

    if (dashboard) {
        dashboard.classList.add("hidden");
    }

}


function showDashboard() {

    const loginPage = document.getElementById("loginPage");
    const dashboard = document.getElementById("dashboard");

    if (loginPage) {
        loginPage.classList.add("hidden");
    }

    if (dashboard) {
        dashboard.classList.remove("hidden");
    }

}


// ===============================
// OBJECT DROPDOWN
// ===============================

function setupObjectDropdown() {

    const dropdown = document.getElementById("objectSelect");

    if (!dropdown) {
        console.error("objectSelect not found");
        return;
    }

    dropdown.innerHTML = "";

    OBJECTS.forEach(objectName => {

        const option = document.createElement("option");

        option.value = objectName;
        option.textContent = objectName;

        dropdown.appendChild(option);

    });

    dropdown.value = selectedObject;

    dropdown.addEventListener("change", async function () {

        selectedObject = this.value;

        console.log("Selected object:", selectedObject);

        offset = 0;
        records = [];
        fields = [];
        hasMore = true;

        await loadObject();

    });

}


// ===============================
// BUTTONS
// ===============================

function setupButtons() {

    const loginButton = document.getElementById("loginBtn");

    if (loginButton) {

        loginButton.addEventListener("click", login);

    }


    const logoutButton = document.getElementById("logoutBtn");

    if (logoutButton) {

        logoutButton.addEventListener("click", logout);

    }


    const refreshButton = document.getElementById("refreshBtn");

    if (refreshButton) {

        refreshButton.addEventListener("click", async () => {

            offset = 0;
            records = [];
            hasMore = true;

            await loadObject();

        });

    }


    const createButton = document.getElementById("createBtn");

    if (createButton) {

        createButton.addEventListener("click", createRecord);

    }


    const closeButton = document.getElementById("closeModalBtn");

    if (closeButton) {

        closeButton.addEventListener("click", closeEditModal);

    }

}


// ===============================
// LOAD OBJECT
// ===============================

async function loadObject() {

    showLoading();

    try {

        await loadFields();

        offset = 0;

        records = [];

        hasMore = true;

        await loadRecords(false);

        renderCreateForm();

    } catch (error) {

        console.error("Failed to load object:", error);

        showMessage("Failed to load " + selectedObject);

    } finally {

        hideLoading();

    }

}


// ===============================
// LOAD FIELDS
// ===============================

async function loadFields() {

    try {

        const response =
            await fetch(`${API_BASE}/api/${selectedObject}/fields`);

        if (!response.ok) {

            throw new Error(
                `Fields API returned ${response.status}`
            );

        }

        const data = await response.json();

        console.log("Fields:", data);

        let receivedFields = [];

        if (Array.isArray(data)) {

            receivedFields = data;

        } else if (Array.isArray(data.fields)) {

            receivedFields = data.fields;

        } else if (Array.isArray(data.data)) {

            receivedFields = data.data;

        }


        // Extract field names
        fields = receivedFields
            .map(field => {

                if (typeof field === "string") {
                    return field;
                }

                return field.name ||
                    field.fieldName ||
                    field.api_name ||
                    field.apiName;

            })
            .filter(Boolean);


        // Remove duplicates
        fields = [...new Set(fields)];


        // Keep maximum 10 fields
        fields = fields.slice(0, 10);


        console.log("Selected fields:", fields);

    } catch (error) {

        console.error("Could not load fields:", error);

        // Fallback fields
        fields = getFallbackFields(selectedObject);

    }

}


// ===============================
// FALLBACK FIELDS
// ===============================

function getFallbackFields(objectName) {

    const fallback = {

        Account: [
            "Id",
            "Name",
            "Phone",
            "Industry",
            "Website"
        ],

        Opportunity: [
            "Id",
            "Name",
            "StageName",
            "Amount",
            "CloseDate"
        ],

        Lead: [
            "Id",
            "FirstName",
            "LastName",
            "Company",
            "Email"
        ],

        Contact: [
            "Id",
            "FirstName",
            "LastName",
            "Email",
            "Phone"
        ],

        Case: [
            "Id",
            "CaseNumber",
            "Subject",
            "Status",
            "Priority"
        ]

    };

    return fallback[objectName] || ["Id"];

}


// ===============================
// LOAD RECORDS
// ===============================

async function loadRecords(loadMore = false) {

    if (loading) {
        return;
    }

    if (!hasMore && loadMore) {
        return;
    }

    loading = true;

    try {

        const url =
    `${API_BASE}/api/${selectedObject}?offset=${offset}&limit=${PAGE_SIZE}`;

        console.log("Loading records:", url);

        const response = await fetch(url);

        if (!response.ok) {

            throw new Error(
                `Records API returned ${response.status}`
            );

        }

        const data = await response.json();

        console.log("Records response:", data);

        let newRecords = [];

        if (Array.isArray(data)) {

            newRecords = data;

        } else if (Array.isArray(data.records)) {

            newRecords = data.records;

        } else if (Array.isArray(data.data)) {

            newRecords = data.data;

        }


        // Add new records
        records = [...records, ...newRecords];


        // Determine if another page exists
        if (newRecords.length < PAGE_SIZE) {

            hasMore = false;

        } else {

            offset += PAGE_SIZE;

        }


        renderTable();

    } catch (error) {

        console.error("Could not load records:", error);

        showMessage(
            "Unable to load records. Please check the backend."
        );

    } finally {

        loading = false;

    }

}


// ===============================
// INFINITE SCROLL
// ===============================

function setupInfiniteScroll() {

    window.addEventListener("scroll", async () => {

        const scrollPosition =
            window.innerHeight + window.scrollY;

        const pageHeight =
            document.documentElement.scrollHeight;


        // When user reaches near bottom
        if (scrollPosition >= pageHeight - 300) {

            if (!loading && hasMore) {

                console.log("Loading next 20 records...");

                await loadRecords(true);

            }

        }

    });

}


// ===============================
// RENDER TABLE
// ===============================

function renderTable() {

    const tableContainer =
        document.getElementById("recordsContainer");

    if (!tableContainer) {

        console.error("recordsContainer not found");

        return;

    }


    if (records.length === 0) {

        tableContainer.innerHTML = `
            <div class="empty-message">
                No ${selectedObject} records found.
            </div>
        `;

        return;

    }


    let html = `
        <div class="table-wrapper">

        <table class="records-table">

        <thead>

        <tr>
    `;


    // Dynamic fields
    fields.forEach(field => {

        html += `
            <th>${formatFieldName(field)}</th>
        `;

    });


    html += `
        <th>Actions</th>
        </tr>

        </thead>

        <tbody>
    `;


    records.forEach(record => {

        const id =
            record.Id ||
            record.id ||
            record.ID ||
            "";


        html += `<tr>`;


        fields.forEach(field => {

            let value = record[field];


            // Salesforce nested value handling
            if (
                value !== null &&
                typeof value === "object"
            ) {

                value =
                    value.Name ||
                    value.name ||
                    JSON.stringify(value);

            }


            if (value === null || value === undefined) {

                value = "";

            }


            html += `
                <td>${escapeHtml(String(value))}</td>
            `;

        });


        html += `
            <td class="actions">

                <button
                    class="view-btn"
                    onclick="viewRecord('${id}')">
                    View
                </button>

                <button
                    class="edit-btn"
                    onclick="editRecord('${id}')">
                    Edit
                </button>

                <button
                    class="delete-btn"
                    onclick="deleteRecord('${id}')">
                    Delete
                </button>

            </td>
        `;


        html += `</tr>`;

    });


    html += `
        </tbody>

        </table>

        </div>
    `;


    if (loading) {

        html += `
            <div class="loading">
                Loading...
            </div>
        `;

    }


    if (!hasMore && records.length >= PAGE_SIZE) {

        html += `
            <div class="end-message">
                All available records loaded.
            </div>
        `;

    }


    tableContainer.innerHTML = html;

}


// ===============================
// CREATE FORM
// ===============================

function renderCreateForm() {

    const formContainer =
        document.getElementById("createFields");

    if (!formContainer) {
        return;
    }


    const editableFields =
        fields.filter(
            field => field.toLowerCase() !== "id"
        );


    formContainer.innerHTML = "";


    editableFields.forEach(field => {

        const input = document.createElement("input");

        input.type = "text";

        input.id = `create_${field}`;

        input.name = field;

        input.placeholder =
            formatFieldName(field);


        formContainer.appendChild(input);

    });

}


// ===============================
// CREATE RECORD
// ===============================

async function createRecord() {

    const data = {};


    fields.forEach(field => {

        if (field.toLowerCase() === "id") {
            return;
        }


        const input =
            document.getElementById(`create_${field}`);


        if (input && input.value.trim() !== "") {

            data[field] = input.value.trim();

        }

    });


    if (Object.keys(data).length === 0) {

        alert("Please enter at least one value.");

        return;

    }


    try {

        const response = await fetch(
            `${API_BASE}/api/${selectedObject}`,
            {
                method: "POST",

                headers: {
                    "Content-Type": "application/json"
                },

                body: JSON.stringify({
                    data: data
                })
            }
        );


        const result = await response.json();


        if (!response.ok) {

            console.error(result);

            alert(
                result.detail ||
                "Failed to create record."
            );

            return;

        }


        alert("Record created successfully.");


        // Clear form
        fields.forEach(field => {

            const input =
                document.getElementById(`create_${field}`);

            if (input) {
                input.value = "";
            }

        });


        // Reload
        offset = 0;
        records = [];
        hasMore = true;

        await loadRecords(false);


    } catch (error) {

        console.error(error);

        alert("Error creating record.");

    }

}


// ===============================
// VIEW RECORD
// ===============================

async function viewRecord(id) {

    try {

        const response =
            await fetch(
                `${API_BASE}/api/${selectedObject}/${id}`
            );


        const data = await response.json();


        if (!response.ok) {

            alert(
                data.detail ||
                "Could not load record."
            );

            return;

        }


        let message = "";


        fields.forEach(field => {

            let value = data[field];


            if (
                value !== null &&
                typeof value === "object"
            ) {

                value =
                    value.Name ||
                    value.name ||
                    JSON.stringify(value);

            }


            if (value === null ||
                value === undefined) {

                value = "";

            }


            message +=
                `${formatFieldName(field)}: ${value}\n`;

        });


        alert(message);

    } catch (error) {

        console.error(error);

        alert("Unable to view record.");

    }

}


// ===============================
// EDIT RECORD
// ===============================

async function editRecord(id) {

    try {

        const response =
            await fetch(
                `${API_BASE}/api/${selectedObject}/${id}`
            );


        const data = await response.json();


        if (!response.ok) {

            alert(
                data.detail ||
                "Could not load record."
            );

            return;

        }


        editingRecord = data;


        const modal =
            document.getElementById("editModal");

        const editFields =
            document.getElementById("editFields");


        if (!modal || !editFields) {

            // Fallback if modal doesn't exist
            await editRecordPrompt(id, data);

            return;

        }


        editFields.innerHTML = "";


        fields.forEach(field => {

            if (field.toLowerCase() === "id") {
                return;
            }


            const input =
                document.createElement("input");


            input.type = "text";

            input.id = `edit_${field}`;

            input.name = field;

            input.placeholder =
                formatFieldName(field);


            let value = data[field];


            if (
                value !== null &&
                typeof value === "object"
            ) {

                value =
                    value.Name ||
                    value.name ||
                    "";

            }


            input.value =
                value === null ||
                value === undefined
                    ? ""
                    : value;


            editFields.appendChild(input);

        });


        modal.classList.remove("hidden");

        modal.style.display = "flex";


        const saveButton =
            document.getElementById("saveEditBtn");


        if (saveButton) {

            saveButton.onclick =
                () => updateRecord(id);

        }


    } catch (error) {

        console.error(error);

        alert("Unable to load record.");

    }

}


// ===============================
// FALLBACK EDIT
// ===============================

async function editRecordPrompt(id, data) {

    const updateData = {};


    fields.forEach(field => {

        if (field.toLowerCase() === "id") {
            return;
        }


        const currentValue =
            data[field] ?? "";


        const newValue =
            prompt(
                formatFieldName(field),
                currentValue
            );


        if (newValue !== null) {

            updateData[field] = newValue;

        }

    });


    if (Object.keys(updateData).length === 0) {
        return;
    }


    await performUpdate(id, updateData);

}


// ===============================
// UPDATE RECORD
// ===============================

async function updateRecord(id) {

    const data = {};


    fields.forEach(field => {

        if (field.toLowerCase() === "id") {
            return;
        }


        const input =
            document.getElementById(`edit_${field}`);


        if (input) {

            data[field] = input.value;

        }

    });


    await performUpdate(id, data);

}


// ===============================
// PERFORM UPDATE
// ===============================

async function performUpdate(id, data) {

    try {

        const response =
            await fetch(
                `${API_BASE}/api/${selectedObject}/${id}`,
                {
                    method: "PATCH",

                    headers: {
                        "Content-Type": "application/json"
                    },

                    body: JSON.stringify({
                        data: data
                    })
                }
            );


        const result = await response.json();


        if (!response.ok) {

            alert(
                result.detail ||
                "Update failed."
            );

            return;

        }


        alert("Record updated successfully.");


        closeEditModal();


        offset = 0;

        records = [];

        hasMore = true;


        await loadRecords(false);


    } catch (error) {

        console.error(error);

        alert("Error updating record.");

    }

}


// ===============================
// DELETE RECORD
// ===============================

async function deleteRecord(id) {

    const confirmed =
        confirm(
            `Are you sure you want to delete this ${selectedObject} record?`
        );


    if (!confirmed) {
        return;
    }


    try {

        const response =
            await fetch(
                `${API_BASE}/api/${selectedObject}/${id}`,
                {
                    method: "DELETE"
                }
            );


        const result =
            await response.json();


        if (!response.ok) {

            alert(
                result.detail ||
                "Delete failed."
            );

            return;

        }


        alert("Record deleted successfully.");


        // Remove locally
        records =
            records.filter(record => {

                const recordId =
                    record.Id ||
                    record.id;

                return recordId !== id;

            });


        renderTable();


    } catch (error) {

        console.error(error);

        alert("Error deleting record.");

    }

}


// ===============================
// CLOSE EDIT MODAL
// ===============================

function closeEditModal() {

    const modal =
        document.getElementById("editModal");


    if (!modal) {
        return;
    }


    modal.classList.add("hidden");

    modal.style.display = "none";

    editingRecord = null;

}


// ===============================
// UI HELPERS
// ===============================

function showLoading() {

    const container =
        document.getElementById("recordsContainer");


    if (container) {

        container.innerHTML = `
            <div class="loading">
                Loading ${selectedObject} records...
            </div>
        `;

    }

}


function hideLoading() {

    // Table will replace loading content.
}


function showMessage(message) {

    const container =
        document.getElementById("recordsContainer");


    if (container) {

        container.innerHTML = `
            <div class="error-message">
                ${escapeHtml(message)}
            </div>
        `;

    }

}


function formatFieldName(field) {

    return field
        .replace(/([a-z])([A-Z])/g, "$1 $2")
        .replace(/_/g, " ");

}


function escapeHtml(value) {

    return value
        .replace(/&/g, "&amp;")
        .replace(/</g, "&lt;")
        .replace(/>/g, "&gt;")
        .replace(/"/g, "&quot;")
        .replace(/'/g, "&#039;");

}


// Make functions available to HTML onclick
window.login = login;
window.logout = logout;
window.viewRecord = viewRecord;
window.editRecord = editRecord;
window.deleteRecord = deleteRecord;
window.closeEditModal = closeEditModal;