#lang racket

(require json)


;; ============================================================
;; VOYAMESH FUNCTIONAL RECOMMENDATION ENGINE
;; ============================================================
;;
;; Input:
;;   JSON object from Python containing:
;;
;;   {
;;     "activities": [...],
;;     "preferences": {
;;       "interests": [...],
;;       "max_activity_cost": number/null,
;;       "min_rating": number/null,
;;       "remaining_budget": number/null
;;     }
;;   }
;;
;; Output:
;;   JSON array containing the ranked activities.
;;
;; Each returned activity also includes:
;;
;;   "why_this_fits": [...]
;;
;; The numeric recommendation score is used internally
;; for sorting but is not returned to the user.
;;
;; Functional ideas used:
;;   - pure helper functions
;;   - map
;;   - filter
;;   - foldl
;;   - sort
;;   - immutable transformations
;;


;; ============================================================
;; BASIC HELPERS
;; ============================================================

(define (hash-value h key [default #f])
  (hash-ref h key default))


(define (safe-number value [default 0])
  (if (number? value)
      value
      default))


(define (optional-number? value)
  (and (number? value)
       (not (equal? value 'null))))


(define (normalize-text value)
  (string-downcase
   (string-trim
    (if (string? value)
        value
        (format "~a" value)))))


(define (normalize-list value)
  (if (list? value)
      value
      '()))


;; ============================================================
;; ACTIVITY VALUES
;; ============================================================

(define (activity-cost activity)
  (safe-number
   (hash-value activity 'cost 0)
   0))


(define (activity-rating activity)
  (safe-number
   (hash-value activity 'rating 0)
   0))


(define (activity-category activity)
  (normalize-text
   (hash-value activity 'category "")))


(define (activity-featured? activity)
  (equal?
   (hash-value activity 'featured #f)
   #t))


(define (activity-name activity)
  (hash-value activity 'name ""))


;; ============================================================
;; PREFERENCE VALUES
;; ============================================================

(define (preference-interests preferences)
  (map normalize-text
       (normalize-list
        (hash-value
         preferences
         'interests
         '()))))


(define (preference-max-cost preferences)
  (hash-value
   preferences
   'max_activity_cost
   'null))


(define (preference-min-rating preferences)
  (hash-value
   preferences
   'min_rating
   'null))


(define (preference-remaining-budget preferences)
  (hash-value
   preferences
   'remaining_budget
   'null))


;; ============================================================
;; MATCH CHECKS
;; ============================================================

(define (interest-match? activity preferences)
  (member
   (activity-category activity)
   (preference-interests preferences)))


(define (within-preferred-cost? activity preferences)
  (define max-cost
    (preference-max-cost preferences))

  (and
   (optional-number? max-cost)
   (<=
    (activity-cost activity)
    max-cost)))


(define (meets-preferred-rating? activity preferences)
  (define min-rating
    (preference-min-rating preferences))

  (and
   (optional-number? min-rating)
   (>=
    (activity-rating activity)
    min-rating)))


(define (within-remaining-budget? activity preferences)
  (define remaining
    (preference-remaining-budget preferences))

  (and
   (optional-number? remaining)
   (<=
    (activity-cost activity)
    remaining)))


;; ============================================================
;; SCORING RULES
;; ============================================================
;;
;; These match recommendation_service.py:
;;
;; +4 category matches an interest
;; +2 within preferred activity cost
;; +2 meets preferred minimum rating
;; +2 fits remaining trip budget
;; +1 featured activity
;;


(define (score-interest activity preferences)
  (if
   (interest-match? activity preferences)
   4
   0))


(define (score-cost activity preferences)
  (if
   (within-preferred-cost? activity preferences)
   2
   0))


(define (score-rating activity preferences)
  (if
   (meets-preferred-rating? activity preferences)
   2
   0))


(define (score-budget activity preferences)
  (if
   (within-remaining-budget? activity preferences)
   2
   0))


(define (score-featured activity)
  (if
   (activity-featured? activity)
   1
   0))


(define (calculate-score activity preferences)
  (+
   (score-interest
    activity
    preferences)

   (score-cost
    activity
    preferences)

   (score-rating
    activity
    preferences)

   (score-budget
    activity
    preferences)

   (score-featured
    activity)))


;; ============================================================
;; WHY THIS FITS
;; ============================================================

(define (reason-interest activity preferences)
  (if
   (interest-match? activity preferences)
   (list
    "Matches one of your interests")
   '()))


(define (reason-cost activity preferences)
  (if
   (within-preferred-cost? activity preferences)
   (list
    "Fits your preferred activity cost")
   '()))


(define (reason-rating activity preferences)
  (if
   (meets-preferred-rating? activity preferences)
   (list
    "Meets your preferred rating")
   '()))


(define (reason-budget activity preferences)
  (if
   (within-remaining-budget? activity preferences)
   (list
    "Fits your current remaining budget")
   '()))


(define (reason-featured activity)
  (if
   (activity-featured? activity)
   (list
    "Featured activity")
   '()))


(define (build-reasons activity preferences)
  (define reasons
    (append
     (reason-interest
      activity
      preferences)

     (reason-cost
      activity
      preferences)

     (reason-rating
      activity
      preferences)

     (reason-budget
      activity
      preferences)

     (reason-featured
      activity)))

  (if
   (empty? reasons)
   (list
    "Available for your destination")
   reasons))


;; ============================================================
;; INTERNAL RECOMMENDATION OBJECT
;; ============================================================

(define (make-ranked-activity activity preferences)
  (hash
   'activity
   activity

   'score
   (calculate-score
    activity
    preferences)

   'reasons
   (build-reasons
    activity
    preferences)))


;; ============================================================
;; SORTING
;; ============================================================

(define (better-recommendation? first second)

  (define first-score
    (hash-value first 'score 0))

  (define second-score
    (hash-value second 'score 0))

  (define first-activity
    (hash-value first 'activity (hash)))

  (define second-activity
    (hash-value second 'activity (hash)))

  (define first-rating
    (activity-rating
     first-activity))

  (define second-rating
    (activity-rating
     second-activity))

  (define first-cost
    (activity-cost
     first-activity))

  (define second-cost
    (activity-cost
     second-activity))

  (define first-name
    (normalize-text
     (activity-name
      first-activity)))

  (define second-name
    (normalize-text
     (activity-name
      second-activity)))

  (cond

    ;; Higher recommendation score first.
    [(> first-score second-score)
     #t]

    [(< first-score second-score)
     #f]

    ;; If scores tie, higher rating first.
    [(> first-rating second-rating)
     #t]

    [(< first-rating second-rating)
     #f]

    ;; If rating also ties, lower cost first.
    [(< first-cost second-cost)
     #t]

    [(> first-cost second-cost)
     #f]

    ;; Final stable-style tie breaker.
    [else
     (string<?
      first-name
      second-name)]))


;; ============================================================
;; OUTPUT TRANSFORMATION
;; ============================================================

(define (add-output-field activity key value)
  (hash-set
   activity
   key
   value))


(define (prepare-output ranked-item)

  (define activity
    (hash-value
     ranked-item
     'activity
     (hash)))

  (define reasons
    (hash-value
     ranked-item
     'reasons
     '()))

  ;; Do not expose the numeric recommendation score.
  ;;
  ;; Only return the original activity information
  ;; plus Why This Fits.
  (add-output-field
   activity
   'why_this_fits
   reasons))


;; ============================================================
;; FUNCTIONAL RECOMMENDATION PIPELINE
;; ============================================================

(define (rank-activities activities preferences)

  ;; MAP:
  ;; Transform each activity into an internal
  ;; recommendation object.
  (define scored
    (map
     (lambda (activity)
       (make-ranked-activity
        activity
        preferences))
     activities))

  ;; SORT:
  ;; Create a new ranked list without changing
  ;; the original list.
  (define sorted
    (sort
     scored
     better-recommendation?))

  ;; MAP:
  ;; Transform internal recommendation objects
  ;; back into activity JSON objects.
  (map
   prepare-output
   sorted))


;; ============================================================
;; INPUT VALIDATION
;; ============================================================

(define (get-input-activities input-data)
  (define value
    (hash-value
     input-data
     'activities
     '()))

  (if
   (list? value)
   value
   '()))


(define (get-input-preferences input-data)
  (define value
    (hash-value
     input-data
     'preferences
     (hash)))

  (if
   (hash? value)
   value
   (hash)))


;; ============================================================
;; MAIN PROGRAM
;; ============================================================

(define (main)

  ;; Python sends one JSON object through stdin.
  (define input-data
    (read-json))

  (define activities
    (get-input-activities
     input-data))

  (define preferences
    (get-input-preferences
     input-data))

  (define recommendations
    (rank-activities
     activities
     preferences))

  ;; Python reads this JSON array from stdout.
  (write-json
   recommendations)

  (newline))


(main)