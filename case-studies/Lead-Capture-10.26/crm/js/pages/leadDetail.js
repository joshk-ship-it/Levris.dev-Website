/**
 * pages/leadDetail.js — Lead Details section.
 *
 * Reads: GET /api/leads/{id} (full lead incl. notes).
 * Writes:
 *   - status change            -> PATCH /api/leads/{id} { status }
 *   - field edits               -> PATCH /api/leads/{id} { name, email, ... }
 *   - next_follow_up_date       -> PATCH /api/leads/{id} { next_follow_up_date }
 *   - add note                  -> POST  /api/leads/{id}/notes { note_text }
 *   - delete                    -> DELETE /api/leads/{id} (after confirm modal)
 *
 * Every mutation re-renders from the server's own response body (the
 * updated lead for PATCH, the created note for POST) — never from an
 * optimistic guess — and surfaces a real error state on failure.
 */
window.CRM = window.CRM || {};

CRM.pages = CRM.pages || {};
CRM.pages.leadDetail = (function () {
  var u = CRM.utils;
  var ui = CRM.ui;

  var EDITABLE_FIELDS = ["name", "email", "phone", "inquiry_type", "property_of_interest", "message"];

  // Explicit field -> error-element-id map (rather than deriving the id by
  // camelCasing the field name) so this can't silently drift out of sync
  // with the ids actually used in editFormHtml() below -- e.g.
  // "property_of_interest" intentionally maps to the shorter #editPropertyError.
  var EDIT_FIELD_ERROR_IDS = {
    name: "editNameError",
    email: "editEmailError",
    phone: "editPhoneError",
    inquiry_type: "editInquiryTypeError",
    property_of_interest: "editPropertyError",
    message: "editMessageError",
    form: "editFormError",
  };

  function duplicateCalloutHtml(lead) {
    if (!lead.possible_duplicate) return "";
    var link = lead.duplicate_of_lead_id
      ? ' <a href="#/leads/' + u.escapeHtml(lead.duplicate_of_lead_id) + '">View original lead &rarr;</a>'
      : "";
    return (
      '<div class="duplicate-callout">' +
      "<strong>Possible duplicate.</strong> This lead shares an email with an earlier inquiry." +
      link +
      "</div>"
    );
  }

  function viewFieldsHtml(lead) {
    return (
      '<div class="detail-field-grid">' +
      field("Name", lead.name) +
      field("Email", lead.email) +
      field("Phone", lead.phone) +
      field("Inquiry type", lead.inquiry_type) +
      field("Property of interest", lead.property_of_interest) +
      field("Source", lead.source) +
      "</div>" +
      '<div class="detail-field-grid" style="margin-top: var(--space-3);">' +
      '<div class="detail-field" style="grid-column: 1 / -1;">' +
      '<p class="detail-field__label">Message</p>' +
      '<p class="detail-field__value">' + (lead.message ? u.escapeHtml(lead.message) : "—") + "</p>" +
      "</div></div>"
    );
  }

  function field(label, value) {
    return (
      '<div class="detail-field">' +
      '<p class="detail-field__label">' + u.escapeHtml(label) + "</p>" +
      '<p class="detail-field__value">' + u.orDash(value) + "</p>" +
      "</div>"
    );
  }

  function editFormHtml(lead) {
    var typeOptions = window.CRM_CONFIG.INQUIRY_TYPES.map(function (t) {
      return '<option value="' + u.escapeHtml(t) + '"' + (lead.inquiry_type === t ? " selected" : "") + ">" + u.escapeHtml(t.charAt(0).toUpperCase() + t.slice(1)) + "</option>";
    }).join("");

    return (
      '<form id="editLeadForm" novalidate>' +
      '<div class="form-row">' +
      '<div class="form-group"><label class="form-label" for="editName">Name</label>' +
      '<input class="form-input" id="editName" name="name" value="' + u.escapeHtml(lead.name) + '" />' +
      '<p class="form-error" id="editNameError"></p></div>' +
      '<div class="form-group"><label class="form-label" for="editEmail">Email</label>' +
      '<input class="form-input" id="editEmail" name="email" type="email" value="' + u.escapeHtml(lead.email) + '" />' +
      '<p class="form-error" id="editEmailError"></p></div>' +
      "</div>" +
      '<div class="form-row">' +
      '<div class="form-group"><label class="form-label" for="editPhone">Phone</label>' +
      '<input class="form-input" id="editPhone" name="phone" value="' + u.escapeHtml(lead.phone) + '" />' +
      '<p class="form-error" id="editPhoneError"></p></div>' +
      '<div class="form-group"><label class="form-label" for="editInquiryType">Inquiry type</label>' +
      '<select class="form-select" id="editInquiryType" name="inquiry_type">' + typeOptions + "</select>" +
      '<p class="form-error" id="editInquiryTypeError"></p></div>' +
      "</div>" +
      '<div class="form-group"><label class="form-label" for="editProperty">Property of interest</label>' +
      '<input class="form-input" id="editProperty" name="property_of_interest" value="' + u.escapeHtml(lead.property_of_interest || "") + '" />' +
      '<p class="form-error" id="editPropertyError"></p></div>' +
      '<div class="form-group"><label class="form-label" for="editMessage">Message</label>' +
      '<textarea class="form-textarea" id="editMessage" name="message">' + u.escapeHtml(lead.message || "") + "</textarea>" +
      '<p class="form-error" id="editMessageError"></p></div>' +
      '<p class="form-error" id="editFormError"></p>' +
      '<div class="page-actions">' +
      '<button type="submit" class="btn btn--primary" id="editSaveBtn">Save changes</button>' +
      '<button type="button" class="btn btn--secondary" id="editCancelBtn">Cancel</button>' +
      "</div>" +
      "</form>"
    );
  }

  function notesHtml(notes) {
    if (!notes || !notes.length) {
      return '<p class="state-block__text" style="text-align:left; padding: 0 0 var(--space-3);">No notes yet.</p>';
    }
    var sorted = notes.slice().sort(function (a, b) {
      return new Date(b.created_at) - new Date(a.created_at);
    });
    var items = sorted
      .map(function (note) {
        return (
          '<li class="note-item">' +
          '<p class="note-item__meta">' + u.formatDateTime(note.created_at) + "</p>" +
          '<p class="note-item__text">' + u.escapeHtml(note.note_text) + "</p>" +
          "</li>"
        );
      })
      .join("");
    return '<ul class="notes-list">' + items + "</ul>";
  }

  function statusOptionsHtml(current) {
    return window.CRM_CONFIG.LEAD_STATUSES.map(function (s) {
      return '<option value="' + u.escapeHtml(s) + '"' + (current === s ? " selected" : "") + ">" + u.escapeHtml(s) + "</option>";
    }).join("");
  }

  function sidebarHtml(lead) {
    return (
      '<div class="panel">' +
      '<div class="detail-section">' +
      '<p class="detail-section__title">Status</p>' +
      '<select class="form-select" id="statusSelect">' + statusOptionsHtml(lead.status) + "</select>" +
      '<p class="form-error" id="statusError"></p>' +
      "</div>" +
      '<div class="detail-section">' +
      '<p class="detail-section__title">Next follow-up date</p>' +
      '<input class="form-input" type="date" id="followUpInput" value="' + u.escapeHtml((lead.next_follow_up_date || "").slice(0, 10)) + '" />' +
      '<div class="page-actions" style="margin-top: var(--space-2);">' +
      '<button type="button" class="btn btn--secondary btn--sm" id="followUpSaveBtn">Save date</button>' +
      '<button type="button" class="btn btn--ghost btn--sm" id="followUpClearBtn">Clear</button>' +
      "</div>" +
      '<p class="form-error" id="followUpError"></p>' +
      "</div>" +
      '<div class="detail-section">' +
      '<p class="detail-section__title">Submitted</p>' +
      '<p class="detail-field__value">' + u.formatDateTime(lead.submitted_at) + "</p>" +
      "</div>" +
      '<div class="detail-section">' +
      '<p class="detail-section__title">Last updated</p>' +
      '<p class="detail-field__value">' + u.formatDateTime(lead.updated_at) + "</p>" +
      "</div>" +
      '<div class="detail-section">' +
      '<button type="button" class="btn btn--danger" id="deleteLeadBtn" style="width:100%;">Delete lead</button>' +
      "</div>" +
      "</div>"
    );
  }

  function layoutHtml(lead, editing) {
    return (
      '<div id="detailBanner"></div>' +
      duplicateCalloutHtml(lead) +
      '<div class="detail-grid">' +
      '<div>' +
      '<div class="panel">' +
      '<div class="panel__header"><h2 class="panel__title">Contact &amp; Inquiry</h2>' +
      (editing ? "" : '<button type="button" class="btn btn--secondary btn--sm" id="editToggleBtn">Edit</button>') +
      "</div>" +
      '<div id="fieldsArea">' + (editing ? editFormHtml(lead) : viewFieldsHtml(lead)) + "</div>" +
      "</div>" +
      '<div class="panel">' +
      '<div class="panel__header"><h2 class="panel__title">Notes</h2></div>' +
      '<div id="notesArea">' + notesHtml(lead.notes) + "</div>" +
      '<form id="addNoteForm">' +
      '<div class="form-group">' +
      '<label class="form-label" for="noteText">Add a note</label>' +
      '<textarea class="form-textarea" id="noteText" placeholder="Call notes, next steps, etc."></textarea>' +
      '<p class="form-error" id="noteError"></p>' +
      "</div>" +
      '<button type="submit" class="btn btn--primary btn--sm" id="addNoteBtn">Add note</button>' +
      "</form>" +
      "</div>" +
      "</div>" +
      sidebarHtml(lead) +
      "</div>"
    );
  }

  function showBanner(container, type, message) {
    var banner = u.qs("#detailBanner", container);
    if (!banner) return;
    banner.innerHTML = '<div class="inline-banner inline-banner--' + type + '">' + u.escapeHtml(message) + "</div>";
    setTimeout(function () {
      banner.innerHTML = "";
    }, 6000);
  }

  function render(container, routeCtx) {
    var leadId = routeCtx.id;
    routeCtx.setHeader("Lead Details", "", '<a class="btn btn--secondary btn--sm" href="#/leads">&larr; Back to All Leads</a>');

    if (!leadId) {
      container.innerHTML = ui.errorBlock("No lead id was given.");
      return;
    }

    container.innerHTML = ui.loadingBlock("Loading lead...");

    var lead = null;
    var editing = false;

    function load() {
      CRM.api.getLead(leadId).then(function (result) {
        if (!CRM.router.isCurrent(routeCtx.token)) return;
        if (!result.ok) {
          var message = result.status === 404 ? "This lead could not be found. It may have been deleted." : ui.describeFailure(result, "Couldn't load this lead.");
          container.innerHTML = ui.errorBlock(message, "leadDetailRetryBtn");
          var retryBtn = u.qs("#leadDetailRetryBtn", container);
          if (retryBtn) retryBtn.addEventListener("click", load);
          return;
        }
        lead = result.body.lead;
        routeCtx.setHeader(lead.name, "Submitted " + u.formatDateTime(lead.submitted_at), '<a class="btn btn--secondary btn--sm" href="#/leads">&larr; Back to All Leads</a>');
        draw();
      });
    }

    function draw() {
      container.innerHTML = layoutHtml(lead, editing);
      bindEvents();
    }

    function bindEvents() {
      // Status change
      var statusSelect = u.qs("#statusSelect", container);
      statusSelect.addEventListener("change", function () {
        var newStatus = statusSelect.value;
        var prev = lead.status;
        statusSelect.disabled = true;
        CRM.api.updateLead(leadId, { status: newStatus }).then(function (result) {
          if (!CRM.router.isCurrent(routeCtx.token)) return;
          if (!result.ok) {
            statusSelect.disabled = false;
            statusSelect.value = prev;
            u.qs("#statusError", container).textContent = ui.describeFailure(result, "Couldn't update status.");
            ui.toast("error", "Status update failed.");
            return;
          }
          // PATCH's response omits `notes` by contract (see lead-schema.md) —
          // preserve the already-loaded notes locally instead of dropping
          // them, and redraw so updated_at/status actually refresh on screen.
          var notes = lead.notes;
          lead = result.body.lead;
          lead.notes = notes;
          draw();
          ui.toast("success", "Status updated to " + lead.status + ".");
        });
      });

      // Edit toggle
      var editToggleBtn = u.qs("#editToggleBtn", container);
      if (editToggleBtn) {
        editToggleBtn.addEventListener("click", function () {
          editing = true;
          draw();
        });
      }

      // Edit form submit / cancel
      var editForm = u.qs("#editLeadForm", container);
      if (editForm) {
        var cancelBtn = u.qs("#editCancelBtn", container);
        cancelBtn.addEventListener("click", function () {
          editing = false;
          draw();
        });
        editForm.addEventListener("submit", function (evt) {
          evt.preventDefault();
          handleEditSubmit(editForm);
        });
      }

      // Add note
      var addNoteForm = u.qs("#addNoteForm", container);
      addNoteForm.addEventListener("submit", function (evt) {
        evt.preventDefault();
        handleAddNote();
      });

      // Follow-up date save/clear
      u.qs("#followUpSaveBtn", container).addEventListener("click", function () {
        var value = u.qs("#followUpInput", container).value;
        handleFollowUpSave(value || null);
      });
      u.qs("#followUpClearBtn", container).addEventListener("click", function () {
        u.qs("#followUpInput", container).value = "";
        handleFollowUpSave(null);
      });

      // Delete
      u.qs("#deleteLeadBtn", container).addEventListener("click", function () {
        ui.confirm(
          {
            title: "Delete this lead?",
            body: "This permanently deletes " + lead.name + " and all of its notes. This cannot be undone.",
            confirmLabel: "Delete",
            danger: true,
          },
          handleDelete
        );
      });
    }

    function validateEditPayload(payload) {
      var errors = {};
      if (!payload.name || !payload.name.trim()) errors.name = "Name is required.";
      if (!payload.email || !/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(payload.email)) errors.email = "A valid email is required.";
      if (!payload.phone || !payload.phone.trim()) errors.phone = "Phone is required.";
      if (window.CRM_CONFIG.INQUIRY_TYPES.indexOf(payload.inquiry_type) === -1) errors.inquiry_type = "Select a valid inquiry type.";
      return errors;
    }

    function clearEditErrors() {
      Object.keys(EDIT_FIELD_ERROR_IDS).forEach(function (key) {
        var el = document.getElementById(EDIT_FIELD_ERROR_IDS[key]);
        if (el) el.textContent = "";
      });
    }

    function showEditErrors(errors) {
      Object.keys(errors).forEach(function (key) {
        var id = EDIT_FIELD_ERROR_IDS[key];
        if (!id) return; // unknown field key from an error response; the
                           // generic #editFormError banner still shows the message.
        var el = document.getElementById(id);
        if (el) el.textContent = errors[key];
      });
    }

    function handleEditSubmit(form) {
      clearEditErrors();
      var payload = {
        name: u.qs("#editName", form).value.trim(),
        email: u.qs("#editEmail", form).value.trim(),
        phone: u.qs("#editPhone", form).value.trim(),
        inquiry_type: u.qs("#editInquiryType", form).value,
        property_of_interest: u.qs("#editProperty", form).value.trim(),
        message: u.qs("#editMessage", form).value.trim(),
      };
      var errors = validateEditPayload(payload);
      if (Object.keys(errors).length) {
        showEditErrors(errors);
        return;
      }
      var saveBtn = u.qs("#editSaveBtn", form);
      saveBtn.disabled = true;
      saveBtn.textContent = "Saving...";
      CRM.api.updateLead(leadId, payload).then(function (result) {
        if (!CRM.router.isCurrent(routeCtx.token)) return;
        saveBtn.disabled = false;
        saveBtn.textContent = "Save changes";
        if (!result.ok) {
          if (result.status === 400 && result.body && result.body.fields) {
            showEditErrors(result.body.fields);
          }
          u.qs("#editFormError", form).textContent = ui.describeFailure(result, "Couldn't save changes.");
          ui.toast("error", "Couldn't save changes.");
          return;
        }
        lead = result.body.lead;
        editing = false;
        draw();
        ui.toast("success", "Lead details updated.");
      });
    }

    function handleAddNote() {
      var textarea = u.qs("#noteText", container);
      var text = textarea.value.trim();
      var errorEl = u.qs("#noteError", container);
      if (!text) {
        errorEl.textContent = "Note text is required.";
        return;
      }
      errorEl.textContent = "";
      var addBtn = u.qs("#addNoteBtn", container);
      addBtn.disabled = true;
      addBtn.textContent = "Adding...";
      CRM.api.addNote(leadId, text).then(function (result) {
        if (!CRM.router.isCurrent(routeCtx.token)) return;
        addBtn.disabled = false;
        addBtn.textContent = "Add note";
        if (!result.ok) {
          errorEl.textContent = ui.describeFailure(result, "Couldn't add note.");
          ui.toast("error", "Couldn't add note.");
          return;
        }
        if (!lead.notes) lead.notes = [];
        lead.notes.push(result.body.note);
        u.qs("#notesArea", container).innerHTML = notesHtml(lead.notes);
        textarea.value = "";
        ui.toast("success", "Note added.");
      });
    }

    function handleFollowUpSave(dateValue) {
      var saveBtn = u.qs("#followUpSaveBtn", container);
      var errorEl = u.qs("#followUpError", container);
      saveBtn.disabled = true;
      CRM.api.updateLead(leadId, { next_follow_up_date: dateValue }).then(function (result) {
        if (!CRM.router.isCurrent(routeCtx.token)) return;
        saveBtn.disabled = false;
        if (!result.ok) {
          errorEl.textContent = ui.describeFailure(result, "Couldn't save follow-up date.");
          ui.toast("error", "Couldn't save follow-up date.");
          return;
        }
        var notes = lead.notes;
        lead = result.body.lead;
        lead.notes = notes;
        draw();
        ui.toast("success", dateValue ? "Follow-up date saved." : "Follow-up date cleared.");
      });
    }

    function handleDelete() {
      var deleteBtn = u.qs("#deleteLeadBtn", container);
      if (deleteBtn) {
        deleteBtn.disabled = true;
        deleteBtn.textContent = "Deleting...";
      }
      CRM.api.deleteLead(leadId).then(function (result) {
        if (!CRM.router.isCurrent(routeCtx.token)) return;
        if (!result.ok) {
          if (deleteBtn) {
            deleteBtn.disabled = false;
            deleteBtn.textContent = "Delete lead";
          }
          showBanner(container, "error", ui.describeFailure(result, "Couldn't delete this lead."));
          ui.toast("error", "Delete failed.");
          return;
        }
        ui.toast("success", "Lead deleted.");
        window.location.hash = "#/leads";
      });
    }

    load();
  }

  CRM.router.register("leads-detail", { render: render });

  return { render: render };
})();
